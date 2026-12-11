📊 За день: от {minimum:+}° до {maximum:+}°.\n"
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

print("Погода успешно опубликована!")"
