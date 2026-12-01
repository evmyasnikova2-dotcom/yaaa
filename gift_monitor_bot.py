"""
Бот-монитор подарков для приватного чата nyxgramprivate на платформе NyxGram.

NyxGram — отдельная платформа со своим Bot API-сервером (nyxgram.new.tg),
который зеркалит интерфейс Telegram Bot API. Код бота пишется так же, как
для Telegram, но все запросы идут на другой домен (см. документацию
NyxGram Bot API).

Как это работает:
- Бот создаётся через @BotFather в NyxGram (там же, в NyxGram).
- Бот добавляется в целевой чат (nyxgramprivate) как участник/админ.
- Бот слушает все новые сообщения в этом чате через long polling.
- Если в сообщении есть объект подарка (message.gift / unique_gift) —
  бот шлёт уведомление ПРЯМО В ТОТ ЖЕ ЧАТ (ответом на сервисное сообщение).
  Отдельный OWNER_CHAT_ID не нужен.

Зависимости:
    pip install python-telegram-bot==21.*

Запуск:
    export BOT_TOKEN="your_nyxgram_bot_token"
    python gift_monitor_bot.py
"""

import logging
import os

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]

# Адрес сервера NyxGram вместо api.telegram.org — см. документацию NyxGram Bot API.
NYXGRAM_BASE_URL = "https://nyxgram.new.tg/bot"
NYXGRAM_BASE_FILE_URL = "https://nyxgram.new.tg/file/bot"

# Если хочешь мониторить только конкретный чат по его chat_id,
# укажи его здесь (можно узнать через getUpdates после добавления бота).
TARGET_CHAT_ID = os.environ.get("TARGET_CHAT_ID")  # опционально, строка/число
if TARGET_CHAT_ID:
    TARGET_CHAT_ID = int(TARGET_CHAT_ID)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    if msg is None:
        return

    chat = update.effective_chat
    if TARGET_CHAT_ID is not None and chat.id != TARGET_CHAT_ID:
        return  # не тот чат — игнорируем

    gift = getattr(msg, "gift", None) or getattr(msg, "unique_gift", None)

    if gift is not None:
        gift_name = getattr(gift, "title", None) or getattr(gift, "id", "неизвестный подарок")
        sender = msg.from_user.full_name if msg.from_user else "неизвестный отправитель"

        text = (
            "🎁 Новый подарок!\n"
            f"Подарок: {gift_name}\n"
            f"От: {sender}"
        )
        # Отвечаем прямо в этот же чат, на сервисное сообщение о подарке
        await msg.reply_text(text)
        logger.info("Gift detected and notified in chat %s: %s", chat.id, gift_name)


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Пошёл нахуй")


def main() -> None:
    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .base_url(NYXGRAM_BASE_URL)
        .base_file_url(NYXGRAM_BASE_FILE_URL)
        .build()
    )

    # Команда /start — должна быть добавлена раньше общего обработчика
    app.add_handler(CommandHandler("start", handle_start))

    # Слушаем все сообщения (включая сервисные) в чатах, где есть бот
    app.add_handler(MessageHandler(filters.ALL, handle_message))

    logger.info("Bot started, polling for gifts...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
