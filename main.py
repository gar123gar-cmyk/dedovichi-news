import os
import json
import time
import uuid
import requests

VK_API = "https://api.vk.ru/method/"

# ===== НАСТРОЙКИ =====
GROUP_ID = 208601837
SOURCES = [
    ("dedovichirajon", {"domain": "dedovichirajon", "count": 25, "filter": "all"}),
    ("voice.dedovichi", {"domain": "voice.dedovichi", "count": 25, "filter": "all"}),
    ("club174105472", {"owner_id": "-174105472", "count": 25, "filter": "all"}),
]
HISTORY_FILE = "published.json"
HOURS_BACK = 24

VK_TOKEN = os.environ["VK_TOKEN"]
GIGA_AUTH_KEY = os.environ.get("GIGA_AUTH_KEY", "")
GIGA_TOKEN = None


def vk(method, params):
    params = dict(params)
    params["access_token"] = VK_TOKEN
    params["v"] = "5.199"
    r = requests.get(VK_API + method, params=params, timeout=30)
    data = r.json()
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


def gigachat_token():
    global GIGA_TOKEN
    if GIGA_TOKEN:
        return GIGA_TOKEN
    r = requests.post(
        "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        headers={
            "Authorization": f"Basic {GIGA_AUTH_KEY}",
            "RqUID": str(uuid.uuid4()),
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "DedovichiNews/1.0",
        },
        data={"scope": "GIGACHAT_API_PERS"},
        timeout=30,
    )
    if r.status_code != 200:
        raise RuntimeError(f"OAuth ошибка {r.status_code}: {r.text[:300]}")
    GIGA_TOKEN = r.json()["access_token"]
    return GIGA_TOKEN


def rewrite(text):
    if not GIGA_AUTH_KEY:
        print("  GigaChat не настроен (секрет не заполнен).")
        return None
    try:
        tok = gigachat_token()
        prompt = (
            "Ты редактор местного паблика посёлка Дедовичи Псковской области. "
            "Перепиши новость совершенно другими словами, своими: 2-3 коротких "
            "предложения, живой простой русский, без канцелярита, без ссылок "
            "на источник, без упоминания того, откуда взята информация. "
            "Не добавляй фактов, которых нет в тексте.\n\nНовость:\n" + text
        )
        r = requests.post(
            "https://gigachat.devices.sberbank.ru/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {tok}",
                "Content-Type": "application/json",
                "User-Agent": "DedovichiNews/1.0",
            },
            json={
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.7,
                "max_tokens": 300,
            },
            timeout=60,
        )
        if r.status_code != 200:
            print(f"  GigaChat вернул {r.status_code}: {r.text[:300]}")
            return None
        answer = r.json()["choices"][0]["message"]["content"].strip()
        return answer if len(answer) > 20 else None
    except Exception as e:
        print(f"  GigaChat не ответил: {e}")
        return None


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

    published = set()
    for n in news:
        print(f"\nОбрабатываем пост от {n['source']}:\n{n['text'][:200]}...")
        new_text = rewrite(n["text"])
        if not new_text:
            print("  Пропускаем: нет пересказа (не публикуем чужой текст).")
            continue
        print(f"  Пересказ: {new_text}")
        try:
            post_to_vk(new_text)
            published.add(n["key"])
            time.sleep(5)
        except RuntimeError as e:
            print(f"  Не удалось опубликовать: {e}")

    if published:
        save_history(seen | published)
        print(f"\nОпубликовано постов: {len(published)}")
    else:
        save_history(seen)
        print("\nНовых постов не опубликовано.")


if __name__ == "__main__":
    main()
