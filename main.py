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
ADD_SOURCE = False   # False — НЕ добавлять строку «Источник: ...» в конец поста
MAX_PHOTOS = 10      # максимум фото на один пост (лимит VK)

VK_TOKEN = os.environ["VK_TOKEN"]
