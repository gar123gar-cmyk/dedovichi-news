import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import json

RSS_URL = "http://xml.informpskov.ru/zagolovki-pai.php"

def get_news():
    request = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "DedovichiNewsBot/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        root = ET.fromstring(response.read())

    news = []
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
            if datetime.now(timezone.utc) - date > timedelta(hours=48):
                continue
        except Exception:
            continue

        if title and link:
            news.append({
                "title": title,
                "link": link,
                "description": description
            })

    return news

def main():
    news = get_news()

    if not news:
        print("Новых материалов о Дедовичах не найдено.")
        return

    print("Найдено материалов:", len(news))

    for item in news[:3]:
        post = (
            "📰 Новости Дедовичей и района\n\n"
            + item["title"]
            + "\n\nПодробнее: "
            + item["link"]
        )
        print("\n--- ПРЕДПРОСМОТР ---\n")
        print(post)

    print("\nПубликация пока отключена. Это тестовый режим.")

if __name__ == "__main__":
    main()
