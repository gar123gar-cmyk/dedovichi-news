
import os
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

# Координаты Дедовичей
LAT = 57.5516
LON = 29.9468

GROUP_ID = 208601837
VK_TOKEN = os.environ["VK_TOKEN"]
VK_VERSION = "5.199"

# Получаем прогноз погоды
url = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAT}&longitude={LON}"
    "&current=temperature_2m,relative_humidity_2m,"
    "apparent_temperature,wind_speed_10m"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
    "precipitation_probability_max"
    "&timezone=Europe/Moscow"
)

response = requests.get(url, timeout=30)
response.raise_for_status()
data = response.json()

current = data["current"]
daily = data["daily"]

temp = round(current["temperature_2m"])
feels = round(current["apparent_temperature"])
wind = round(current["wind_speed_10m"])
humidity = round(current["relative_humidity_2m"])
rain = daily["precipitation_probability_max"][0]
maximum = round(daily["temperature_2m_max"][0])
minimum = round(daily["temperature_2m_min"][0])

weather_codes = {
    0: "Ясно",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Облачно",
    45: "Туман",
    48: "Туман",
    51: "Небольшая морось",
    53: "Морось",
    55: "Сильная морось",
    61: "Небольшой дождь",
    63: "Дождь",
    65: "Сильный дождь",
    71: "Небольшой снег",
    73: "Снег",
    75: "Сильный снег",
    80: "Ливень",
    81: "Ливень",
    82: "Сильный ливень",
    85: "Снегопад",
    86: "Сильный снегопад",
    95: "Гроза"
}

condition = weather_codes.get(
    daily["weather_code"][0], "Переменная погода"
)

# Создаём картинку
W, H = 1200, 800
img = Image.new("RGB", (W, H), "#dceefa")
draw = ImageDraw.Draw(img)

try:
    title_font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 62
    )
    big_font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 120
    )
    font = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 38
    )
except OSError:
    title_font = big_font = font = ImageFont.load_default()

draw.rounded_rectangle(
    (40, 40, 1160, 760),
    radius=45,
    fill="#ffffff"
)

draw.text(
    (90, 90),
    "ПОГОДА В ДЕДОВИЧАХ",
    font=title_font,
    fill="#244c70"
)

draw.text(
    (100, 220),
    f"{temp:+}°",
    font=big_font,
    fill="#2675a8"
)

draw.text(
    (570, 270),
    condition,
    font=title_font,
    fill="#244c70"
)

lines = [
    f"Ощущается как: {feels:+}°",
    f"Сегодня: {minimum:+}° ... {maximum:+}°",
    f"Вероятность осадков: {rain}%",
    f"Ветер: {wind} км/ч",
    f"Влажность: {humidity}%"
]

y = 420

for line in lines:
    draw.text(
        (110, y),
        line,
        font=font,
        fill="#35536b"
    )
    y += 55

draw.text(
    (100, 700),
    "Хорошего дня! Подслушано Дедовичи",
    font=font,
    fill="#2675a8"
)

img.save("weather.jpg", quality=92)

# Загружаем фотографию в VK
upload_response = requests.post(
    "https://api.vk.com/method/photos.getWallUploadServer",
    data={
        "group_id": GROUP_ID,
        "access_token": VK_TOKEN,
        "v": VK_VERSION
    },
    timeout=30
).json()

if "error" in upload_response:
    raise Exception(upload_response["error"])

upload_url = upload_response["response"]["upload_url"]

with open("weather.jpg", "rb") as photo:
    uploaded = requests.post(
        upload_url,
        files={"photo": photo},
        timeout=60
    ).json()

saved_response = requests.post(
    "https://api.vk.com/method/photos.saveWallPhoto",
    data={
        "group_id": GROUP_ID,
        "photo": uploaded["photo"],
        "server": uploaded["server"],
        "hash": uploaded["hash"],
        "access_token": VK_TOKEN,
        "v": VK_VERSION
    },
    timeout=30
).json()

if "error" in saved_response:
    raise Exception(saved_response["error"])

saved = saved_response["response"][0]

# Текст публикации
message = (
    "🌤 Доброе утро, Дедовичи!\n\n"
    f"Сегодня в нашем посёлке: {condition.lower()}.\n"
    f"🌡 Сейчас {temp:+}°, ощущается как {feels:+}°.\n"
    f"📊 За день: от {minimum:+}° до {maximum:+}°.\n"
    f"🌧 Вероятность осадков: {rain}%.\n"
    f"💨 Ветер: {wind} км/ч.\n"
    f"💧 Влажность: {humidity}%.\n\n"
    "Желаем всем хорошего дня! ❤️\n"
    "Подслушано Дедовичи"
)

# Публикуем запись
result = requests.post(
    "https://api.vk.com/method/wall.post",
    data={
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": message,
        "attachments": (
            f"photo{saved['owner_id']}_{saved['id']}"
        ),
        "access_token": VK_TOKEN,
        "v": VK_VERSION
    },
    timeout=30
).json()

if "error" in result:
    raise Exception(result["error"])

print("Погода успешно опубликована!")
