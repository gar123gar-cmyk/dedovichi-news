import os
import json
import time
import requests

VK_API = "https://api.vk.ru/method/"

# ===== НАСТРОЙКИ =====
GROUP_ID = 208601837   # твоя новостная группа
SOURCES = [
    ("dedovichirajon", {"domain": "dedovichirajon", "count": 25, "filter": "all"}),
    ("voice.dedovichi", {"domain": "voice.dedovichi", "count": 25, "filter": "all"}),
    ("club174105472", {"owner_id": "-174105472", "count": 25, "filter": "all"}),
]
HISTORY_FILE = "published.json"
HOURS_BACK = 24
ADD_SOURCE = False  # False — НЕ добавлять строку «Источник: ...» в конец поста

VK_TOKEN = os.environ["VK_TOKEN"]


def vk(method, params):
    params = dict(params)
    params["access_token"] = VK_TOKEN
    params["v"] = "5.199"
    r = requests.get(VK_API + method, params=params, timeout=30)
    try:
        data = r.json()
    except ValueError:
        # VK вернул не JSON (сбой, HTML-страницу, пустой ответ)
        raise RuntimeError(
            f"Ошибка VK ({method}): ответ не JSON "
            f"(HTTP {r.status_code}): {r.text[:200]!r}"
        )
    if "error" in data:
        raise RuntimeError(f"Ошибка VK ({method}): {data['error']}")
    return data["response"]


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except (OSError, json.JSONDecodeError):
        return set()


def save_history(seen):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(seen), f, ensure_ascii=False)


def clean_text(t):
    return " ".join(t.replace("\n\n", "\n").split()).strip()


def collect_news(seen):
    cutoff = time.time() - HOURS_BACK * 3600
    news = []
    for name, params in SOURCES:
        print(f"Проверяем источник: {name}")
        try:
            resp = vk("wall.get", params)
        except RuntimeError as e:
            print(f"  Не удалось получить посты: {e}")
            continue
        for item in resp.get("items", []):
            key = f"{name}_{item['id']}"
            if key in seen or item.get("date", 0) < cutoff:
                continue
            text = clean_text(item.get("text", ""))
            if len(text) < 60:
                continue
            news.append({"key": key, "source": name, "text": text})
    return news


def post_to_vk(text):
    vk("wall.post", {
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": text,
    })
    print("Опубликовано.")


def main():
    seen = load_history()
    news = collect_news(seen)
    print(f"Найдено свежих материалов: {len(news)}")

    published_any = False
    for n in news:
        text = n["text"]
        if ADD_SOURCE:
            text += f"\n\nИсточник: https://vk.com/{n['source']}"
        print(f"\nПубликуем пост от {n['source']}:\n{text[:200]}...")
        try:
            post_to_vk(text)
        except RuntimeError as e:
            print(f"  Не удалось опубликовать: {e}")
            continue
        # записываем сразу после успешной публикации,
        # чтобы сбой в середине запуска не привёл к повторам
        seen.add(n["key"])
        save_history(seen)
        published_any = True
        time.sleep(5)

    if published_any:
        print("\nПосты опубликованы, история сохранена.")
    else:
        print("\nНовых постов не опубликовано.")


if __name__ == "__main__":
    main()
