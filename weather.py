import os
import requests
from PIL import Image, ImageDraw, ImageFont

LAT = 57.5516
LON = 29.9468
GROUP_ID = 208601837
TOKEN = os.environ["VK_TOKEN"]
VERSION = "5.199"

# Прогноз погоды
url = (
    "https://api.open-meteo.com/v1/forecast"
    f"?latitude={LAT}&longitude={LON}"
    "&current=temperature_2m,apparent_temperature,wind_speed_10m"
    "&daily=weather_code,temperature_2m_max,temperature_2m_min,"
    "precipitation_probability_max"
    "&timezone=Europe/Moscow"
)

r = requests.get(url, timeout=30)
r.raise_for_status()
data = r.json()

cur = data["current"]
day = data["daily"]

temp = round(cur["temperature_2m"])
feels = round(cur["apparent_temperature"])
wind = round(cur["wind_speed_10m"])
rain = day["precipitation_probability_max"][0]
low = round(day["temperature_2m_min"][0])
high = round(day["temperature_2m_max"][0])

codes = {
    0: "Ясно", 1: "Преимущественно ясно",
    2: "Переменная облачность", 3: "Облачно",
    45: "Туман", 48: "Туман",
    51: "Морось", 53: "Морось", 55: "Морось",
    61: "Небольшой дождь", 63: "Дождь", 65: "Сильный дождь",
    71: "Небольшой снег", 73: "Снег", 75: "Сильный снег",
    80: "Ливень", 81: "Ливень", 82: "Сильный ливень",
    85: "Снегопад", 86: "Сильный снегопад", 95: "Гроза"
}
condition = codes.get(day["weather_code"][0], "Переменная облачность")

# Картинка прогноза
img = Image.new("RGB", (1200, 800), "#dceefa")
draw = ImageDraw.Draw(img)

normal = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

title = ImageFont.truetype(bold, 58)
large = ImageFont.truetype(bold, 120)
font = ImageFont.truetype(normal, 38)

draw.rounded_rectangle((40, 40, 1160, 760), radius=45, fill="white")
draw.text((90, 90), "ПОГОДА В ДЕДОВИЧАХ", font=title, fill="#244c70")
draw.text((100, 220), f"{temp:+}°", font=large, fill="#2675a8")
draw.text((570, 265), condition, font=title, fill="#244c70")

lines = [
    f"Ощущается как: {feels:+}°",
    f"Сегодня: {low:+}° ... {high:+}°",
    f"Вероятность осадков: {rain}%",
    f"Ветер: {wind} км/ч"
]

y = 420
for line in lines:
    draw.text((105, y), line, font=font, fill="#35536b")
    y += 65

draw.text((95, 700), "Хорошего дня! Подслушано Дедовичи", font=font, fill="#2675a8")
img.save("weather.jpg", quality=92)

# Загрузка изображения в VK
upload = requests.post(
    "https://api.vk.com/method/photos.getWallUploadServer",
    data={"group_id": GROUP_ID, "access_token": TOKEN, "v": VERSION},
    timeout=30
).json()

if "error" in upload:
    raise Exception(str(upload["error"]))

with open("weather.jpg", "rb") as photo:
    uploaded = requests.post(
        upload["response"]["upload_url"],
        files={"photo": photo},
        timeout=60
    ).json()

saved = requests.post(
    "https://api.vk.com/method/photos.saveWallPhoto",
    data={
        "group_id": GROUP_ID,
        "photo": uploaded["photo"],
        "server": uploaded["server"],
        "hash": uploaded["hash"],
        "access_token": TOKEN,
        "v": VERSION
    },
    timeout=30
).json()

if "error" in saved:
    raise Exception(str(saved["error"]))

photo_info = saved["response"][0]

# Текст публикации
message = (
    "Доброе утро, Дедовичи!\n\n"
    f"Сегодня: {condition.lower()}.\n"
    f"Сейчас: {temp:+} градусов.\n"
    f"Ощущается как: {feels:+} градусов.\n"
    f"За день: от {low:+} до {high:+} градусов.\n"
    f"Вероятность осадков: {rain}%.\n"
    f"Ветер: {wind} км/ч.\n\n"
    "Желаем всем хорошего дня!\n"
    "Подслушано Дедовичи"
)

# Публикация на стене сообщества
result = requests.post(
    "https://api.vk.com/method/wall.post",
    data={
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": message,
        "attachments": f"photo{photo_info['owner_id']}_{photo_info['id']}",
        "access_token": TOKEN,
        "v": VERSION
    },
    timeout=30
).json()

if "error" in result:
    raise Exception(str(result["error"]))

print("Погода успешно опубликована!")
