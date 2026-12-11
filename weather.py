import os
import requests

LAT = 57.5516
LON = 29.9468
GROUP_ID = 208601837
TOKEN = os.environ["VK_TOKEN"]
VERSION = "5.199"

# Получаем прогноз погоды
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
    0: "Ясно",
    1: "Преимущественно ясно",
    2: "Переменная облачность",
    3: "Облачно",
    45: "Туман",
    48: "Туман",
    51: "Морось",
    53: "Морось",
    55: "Морось",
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

condition = codes.get(
    day["weather_code"][0],
    "Переменная облачность"
)

# Формируем текст публикации
message = (
    "Доброе утро, Дедовичи! ☀️\n\n"
    f"Сегодня: {condition.lower()}.\n"
    f"Сейчас: {temp:+} градусов.\n"
    f"Ощущается как: {feels:+} градусов.\n"
    f"За день: от {low:+} до {high:+} градусов.\n"
    f"Вероятность осадков: {rain}%.\n"
    f"Ветер: {wind} км/ч.\n\n"
    "Желаем всем хорошего дня! ❤️\n"
    "Поселок Дедовичи"
)

# Публикуем запись с готовой фотографией
result = requests.post(
    "https://api.vk.com/method/wall.post",
    data={
        "owner_id": -GROUP_ID,
        "from_group": 1,
        "message": message,
        "attachments": "photo-208601837_457241277",
        "access_token": TOKEN,
        "v": VERSION
    },
    timeout=30
).json()

if "error" in result:
    raise Exception(str(result["error"]))

print("Погода успешно опубликована!")
