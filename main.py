import os
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import json

RSS_URLS = [
    "http://xml.informpskov.ru/vse-zagolovki.php",
    "http://xml.informpskov.ru/zagolovki-pai.php"
]

VK_TOKEN = os.environ.get("VK_TOKEN")
VK_API = "https://api.vk.com/method/wall.post"
VK_VERSION = "5.199"
VK_GROUP_ID = -208601837
STATE_FILE = "published.json"

def get_news():
    news = []
    seen_links = set()

    for rss_url in RSS_URLS:
        print("Проверяем источник:", rss_url)

        try:
            request = urllib.request.Request(
                rss_url,
                headers={"User-Agent": "DedovichiNewsBot/1.0"}
            )

            with urllib.request.urlopen(request, timeout=30) as response:
                root = ET.fromstring(response.read())

            for item in root.findall(".//item"):
                title = item.findtext("title", "").strip()
                link = item.findtext("link", "").strip()
                description = item.findtext("description", "").strip()
                pub_date = item.findtext("pubDate", "")

                text = (title + " " + description).lower()

                if "дедович" not in text:
                    continue

                try:
                    date = parsedate_to_datetime(pub_date)

                    if date.tzinfo is None:
                        date = date.replace(tzinfo=timezone.utc)

                    age = datetime.now(timezone.utc) - date

                    if age < timedelta(0) or age > timedelta(hours=48):
                        continue

                except Exception:
                    continue

                if title and link and link not in seen_links:
                    news.append({
                        "title": title,
                        "link": link,
                        "description": description
                    })
                    seen_links.add(link)

        except Exception as error:
            print("Ошибка источника:", error)

    print("Всего найдено местных материалов:", len(news))
    return news

def load_published():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as file:
            return set(json.load(file))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()

def save_published(published):
    with open(STATE_FILE, "w", encoding="utf-8") as file:
        json.dump(
            sorted(published),
            file,
            ensure_ascii=False,
            indent=2
        )

def publish_to_vk(message):
    if not VK_TOKEN:
        raise RuntimeError("Не найден секрет VK_TOKEN")

    data = urllib.parse.urlencode({
        "access_token": VK_TOKEN,
        "v": VK_VERSION,
        "owner_id": VK_GROUP_ID,
        "message": message,
        "from_group": 1
    }).encode("utf-8")

    request = urllib.request.Request(VK_API, data=data)

    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read().decode("utf-8"))

    if "error" in result:
        raise RuntimeError("Ошибка VK API: " + str(result["error"]))

    print("Запись опубликована. ID:", result["response"]["post_id"])

def main():
    if not VK_TOKEN:
        raise RuntimeError("Не найден секрет VK_TOKEN в GitHub")

    news = get_news()
    published = load_published()

    if not news:
        print("Новых материалов о Дедовичах не найдено.")
        return

    new_count = 0

    for item in news:
        if item["link"] in published:
            continue

        message = (
            "📰 Новости Дедовичей и района\n\n"
            + item["title"]
            + "\n\nПодробнее: "
            + item["link"]
        )

        print("Публикуем:", item["title"])

        publish_to_vk(message)

        published.add(item["link"])
        save_published(published)

        new_count += 1

    print("Новых публикаций:", new_count)

if __name__ == "__main__":
    main()

    print("Новых публикаций:", new_count)

if __name__ == "__main__":
    main()
