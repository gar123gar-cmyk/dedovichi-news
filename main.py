import os
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
import json

RSS_URLS = [
    "https://informpskov.ru/rss.xml",
    "https://pln-pskov.ru/rss.php"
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

            with
