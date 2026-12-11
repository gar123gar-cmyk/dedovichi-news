
import os
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO

LAT = 56.85
LON = 29.32

url = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAT}&longitude={LON}"
    "&current=temperature_2m,relative_humidity_2m,"
    "apparent_temperature,precipitation,wind_speed_10m"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
    "precipitation_probability_max&timezone=Europe/Moscow"
)

data = requests.get(url, timeout=30).json()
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

condition = weather_codes.get(daily["weather_code"][0], "Погода")

W, H = 1200, 800
img = Image.new("RGB", (W, H), "#dceefa")
draw = ImageDraw.Draw(img)

try:
    title_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 66)
    big_font = ImageFont.truetype("DejaVuSans-Bold.ttf", 110)
    font = ImageFont.truetype("DejaVuSans.ttf", 38)
except:
    title_font = big_font = font = ImageFont.load_default()

draw.rounded_rectangle((45, 45, 1155, 755), radius=45, fill="#ffffff")
draw.text((100, 95), "ПОГОДА В ДЕДОВИЧАХ", font=title_font, fill="#244c70")
draw.text((100, 225), f"{temp:+}°", font=big_font, fill="#2675a8")
draw.text((570, 260), condition, font=title_font, fill="#244c70")

lines = [
    f"Ощущается как: {feels:+}°",
    f"Сегодня: {minimum:+}° ... {maximum:+}°",
    f"Вероятность осадков: {rain}%",
    f"Ветер: {wind} км/ч",
    f"Влажность: {humidity}%",
]

y = 430
for line in lines:
    draw.text((110, y), line, font=font, fill="#35536b")
    y += 58

draw.text((110, 690), "Хорошего дня! Подслушано Дедовичи", font=font, fill="#2675a8")

img.save("weather.jpg", quality=90)

token = os.environ["VK_TOKEN"]
group_id = 208601837

upload_server = requests.post(
    "https://api.vk.com/method/photos.getWallUploadServer",
    data={"group_id": group_id, "access_token": token, "v": "5.199"}
).json()["response"]["upload_url"]

with open("weather.jpg", "rb") as photo:
    uploaded = requests.post(upload_server, files={"photo": photo}).json()

saved = requests.post(
    "https://api.vk.com/method/photos.saveWallPhoto",
    data={
        "group_id": group_id,
        "photo": uploaded["photo"],
        "server": uploaded["server"],
        "hash": uploaded["hash"],
        "access_token": token,
        "v": "5.199"
    }
).json()["response"][0]

message = (
    f"🌤 Доброе утро, Дедовичи!\n\n"
    f"Сегодня: {condition.lower()}.\n"
    f"Температура сейчас {temp:+}°, ощущается как {feels:+}°.\n"
    f"За день: от {minimum:+}° до {maximum:+}°.\n"
    f"Вероятность осадков — {rain}%.\n"
    f"Ветер — {wind} км/ч.\n\n"
    "Желаем всем хорошего дня! ❤️"
)

result = requests.post(
    "https://api.vk.com/method/wall.post",
    data={
        "owner_id": -group_id,
        "from_group": 1,
        "message": message,
        "attachments": f"photo{saved['owner_id']}_{saved['id']}",
        "access_token": token,
        "v": "5.199"
    }
).json()

if "error" in result:
    raise Exception(result["error"])

print("Публикация погоды успешно создана!")
