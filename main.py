import os
import json
import time
import requests

VK_API = "https://api.vk.ru/method/"

# ===== НАСТРОЙКИ =====
GROUP_ID = 208601837   # твоя новостная группа
SOURCES = [
    {"domain": "dedovichirajon", "count": 25},
    {"domain": "voice.dedovichi", "count": 25},
    {"owner_id": "-174105472", "count": 25},
]
HISTORY_FILE = "published.json"
HOURS_BACK = 24
ADD_SOURCE = False   # False — НЕ добавлять строку «Источник: ...» в конец поста
MAX_PHOTOS = 10      # максимум вложений на один пост (лимит VK)
MAX_POST_LEN = 3500  # обрезка длинного текста

VK_TOKEN = os.environ["VK_TOKEN"]


def vk(method, **params):
    params["access_token"] = VK_TOKEN
    params["v"] = "5.199"
    r = requests.post(VK_API + method, data=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    if "error" in data:
        raise RuntimeError(f"{method}: {data['error']['error_msg']}")
    return data["response"]


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()


def save_history(history):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted(history), f, ensure_ascii=False)


def collect_attachments(post):
    atts = []
    for a in post.get("attachments", []):
        t = a.get("type")
        if t == "photo":
            p = a["photo"]
            atts.append(f"photo{p['owner_id']}_{p['id']}")
        elif t == "video":
            v = a["video"]
            atts.append(f"video{v['owner_id']}_{v['id']}")
        if len(atts) >= MAX_PHOTOS:
            break
    return ",".join(atts)


def main():
    history = load_history()
    border = time.time() - HOURS_BACK * 3600
    published = 0

    for src in SOURCES:
        name = src.get("domain") or src.get("owner_id")
        try:
            resp = vk("wall.get", **src)
        except Exception as e:
            print(f"[!] {name}: не удалось получить записи — {e}")
            continue

        posts = resp.get("items", [])
        print(f"[i] {name}: получено {len(posts)} записей")

        for post in posts:
            pid = f"{post['owner_id']}_{post['id']}"
            if pid in history:
                continue
            if post.get("date", 0) < border:
                continue
            if post.get("marked_as_ads") == 1:
                continue

            text = (post.get("text") or "").strip()
            if not text:
                continue

            source_label = ""
            if ADD_SOURCE:
                source_label = f"\n\nИсточник: vk.com/wall{pid}"
            message = (text[:MAX_POST_LEN] + "…" if len(text) > MAX_POST_LEN else text) + source_label
            attachments = collect_attachments(post)

            try:
                vk("wall.post",
                   owner_id=-GROUP_ID,
                   from_group=1,
                   message=message,
                   attachments=attachments)
                print(f"[+] Опубликовано: {pid} — {message[:60].replace(chr(10), ' ')}")
                history.add(pid)
                published += 1
            except Exception as e:
                print(f"[!] Ошибка публикации {pid} — {e}")

    save_history(history)
    print(f"[i] Итог: опубликовано {published} записей")
    if published == 0:
        print("[i] Новых записей за последние 24 часа не найдено")


if __name__ == "__main__":
    main()
