"""Telegram-бот «Педагогика».

Локально без WEBHOOK_URL запускается через polling.
На Render задайте RENDER_EXTERNAL_URL или WEBHOOK_URL — бот перейдёт на webhook.
"""

from __future__ import annotations

import logging
import os
from urllib.parse import urlparse

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

load_dotenv()

log = logging.getLogger("pedagogika_bot")
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

START_TEXT = """Здравствуйте! 🤍

Этот бот поможет Вам попасть в «Педагогику» пространство полезных материалов для логопедов, педагогов и родителей.

Внутри Вас ждут авторские пособия, карточки для занятий, артикуляционная гимнастика, игры, рабочие листы, курсы и готовые материалы для развития речи.

Всё необходимое для интересных и эффективных занятий в одном месте.

Добро пожаловать! 🤍"""


def configured_url(name: str) -> str:
    value = os.getenv(name, "").strip()
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        return value.rstrip("/")
    return ""


def button_or_callback(label: str, callback: str, url: str = "") -> InlineKeyboardButton:
    if url:
        return InlineKeyboardButton(label, url=url)
    return InlineKeyboardButton(label, callback_data=callback)


def start_keyboard() -> InlineKeyboardMarkup:
    channel_url = configured_url("PEDAGOGIKA_CHANNEL_URL")
    support_url = configured_url("PEDAGOGIKA_SUPPORT_URL") or "https://t.me/pedagogikasupport_bot"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Оплатить доступ", callback_data="access")],
        [button_or_callback("🧁 Подробнее о канале", "channel", channel_url)],
        [InlineKeyboardButton("🎁 Купить в подарок", callback_data="gift")],
        [InlineKeyboardButton("🎟️Промокод", callback_data="promo")],
        [InlineKeyboardButton("👩🏻‍💻 Служба поддержки", url=support_url)],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message is None:
        return
    await update.message.reply_text(START_TEXT, reply_markup=start_keyboard())


async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    if query is None:
        return
    await query.answer()

    responses = {
        "channel": "Ссылка на канал пока недоступна.",
        "access": "Оплата доступа пока недоступна. Никаких списаний не будет.",
        "gift": "Подарочный доступ пока недоступен. Никаких списаний не будет.",
        "app": "Приложение временно убрано из меню. Чтобы обновить кнопки, отправьте /start.",
        "promo": "Активация промокодов пока недоступна.",
        "support": "Служба поддержки: https://t.me/pedagogikasupport_bot",
    }
    text = responses.get(query.data)
    if text and query.message is not None:
        await query.message.reply_text(text)


def build_application() -> Application:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN")

    application = Application.builder().token(token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_click))
    return application


def run() -> None:
    application = build_application()
    port = int(os.getenv("PORT", "8080"))
    base_url = configured_url("WEBHOOK_URL") or configured_url("RENDER_EXTERNAL_URL")
    webhook_path = os.getenv("TELEGRAM_WEBHOOK_PATH", "telegram-webhook").strip("/")
    webhook_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip() or None

    if base_url:
        webhook_url = f"{base_url}/{webhook_path}"
        log.info("Запускаю webhook на порту %s", port)
        application.run_webhook(
            listen="0.0.0.0",
            port=port,
            url_path=webhook_path,
            webhook_url=webhook_url,
            secret_token=webhook_secret,
            drop_pending_updates=False,
        )
    else:
        log.info("WEBHOOK_URL не задан, запускаю polling")
        application.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    run()
