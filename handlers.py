from telegram import ReplyKeyboardMarkup

import config
import photo_service
import storage

BTN_RANDOM = "Случайное фото"
BTN_SEARCH = "Поиск фото"

KEYBOARD = ReplyKeyboardMarkup(
    [[BTN_RANDOM, BTN_SEARCH]], resize_keyboard=True
)


async def start(update, context):
    context.user_data["waiting_search"] = False
    await update.message.reply_text(
        "Привет! Я бот с фотографиями.\n\n"
        "Случайное фото — пришлю любое фото\n"
        "Поиск фото — нажмите, затем напишите, что искать "
        "(можно по-русски или по-английски)\n\n"
        "История ваших запросов: /history",
        reply_markup=KEYBOARD,
    )


async def _reply_photo(update, url, caption=None):
    try:
        await update.message.reply_photo(photo=url, caption=caption)
        return
    except Exception as e:
        print("Telegram не смог скачать по ссылке:", e)

    try:
        data = await photo_service.download(url)
    except photo_service.PhotoError as e:
        print("Ошибка скачивания:", e)
        await update.message.reply_text("Фото нашлось, но скачать не удалось. Попробуйте ещё раз.")
        return
    await update.message.reply_photo(photo=data, caption=caption)


async def send_random(update, context):
    context.user_data["waiting_search"] = False
    try:
        data = await photo_service.get_random_photo(
            config.DEFAULT_WIDTH, config.DEFAULT_HEIGHT
        )
    except photo_service.PhotoError as e:
        print("Ошибка random:", e)
        await update.message.reply_text("Не удалось получить фото. Попробуйте позже.")
        return
    await update.message.reply_photo(photo=data)


async def ask_search(update, context):
    context.user_data["waiting_search"] = True
    await update.message.reply_text("Напишите, какое фото найти (например: толпа людей или cat):")


async def do_search(update, context, keyword):
    try:
        url = await photo_service.search_photo_url(keyword)
    except photo_service.PhotoError as e:
        print("Ошибка search:", e)
        await update.message.reply_text(
            "Ничего не нашёл по этому запросу. Нажмите «Поиск фото» и попробуйте другое слово."
        )
        return
    storage.add_query(update.effective_user.id, keyword)
    await _reply_photo(update, url, caption=f"Запрос: {keyword}")


async def history_command(update, context):
    history = storage.get_history(update.effective_user.id)
    if not history:
        await update.message.reply_text("История пока пуста. Попробуйте «Поиск фото».")
        return
    lines = [f"{i}. {q}" for i, q in enumerate(history, start=1)]
    await update.message.reply_text("Ваши последние запросы:\n" + "\n".join(lines))


async def text_message(update, context):
    text = update.message.text.strip()

    if text == BTN_RANDOM:
        await send_random(update, context)
    elif text == BTN_SEARCH:
        await ask_search(update, context)
    elif context.user_data.get("waiting_search"):
        context.user_data["waiting_search"] = False
        await do_search(update, context, text)
    else:
        await update.message.reply_text(
            "Выберите действие кнопкой внизу: «Случайное фото» или «Поиск фото».",
            reply_markup=KEYBOARD,
        )


async def error_handler(update, context):
    print("Ошибка:", context.error)