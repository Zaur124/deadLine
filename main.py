"""Точка входа DeadlineBot.

Каркас проекта: при запуске выводит сообщение «Проект запущен» и стартует
Telegram-бота, который отвечает на команду /start.
"""

import asyncio
import os
import sys

from dotenv import load_dotenv

from database import init_db


def build_start_text(first_name: str | None) -> str:
    """Формирует текст приветствия для команды /start."""
    name = first_name or "студент"
    return (
        f"Привет, {name}! Я DeadlineBot.\n"
        "Скоро я научусь запоминать дедлайны и напоминать о них."
    )


async def run_bot(token: str, proxy: str | None = None) -> None:
    """Создаёт бота, регистрирует обработчик /start и запускает опрос Telegram."""
    from aiogram import Bot, Dispatcher
    from aiogram.filters import CommandStart
    from aiogram.types import Message

    # Если Telegram недоступен напрямую, можно указать прокси в .env (PROXY_URL).
    session = None
    if proxy:
        from aiogram.client.session.aiohttp import AiohttpSession

        session = AiohttpSession(proxy=proxy)

    bot = Bot(token=token, session=session)
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def handle_start(message: Message) -> None:
        first_name = message.from_user.first_name if message.from_user else None
        await message.answer(build_start_text(first_name))

    await dp.start_polling(bot)


def main() -> int:
    print("Проект запущен")
    load_dotenv()
    init_db()
    print("База данных готова")
    token = os.getenv("BOT_TOKEN")
    if not token:
        print("BOT_TOKEN не найден: создайте файл .env по образцу .env.example.")
        return 1
    proxy = os.getenv("PROXY_URL") or None
    if proxy:
        print(f"Используется прокси: {proxy}")
    try:
        asyncio.run(run_bot(token, proxy))
    except ImportError:
        print("Библиотека aiogram не установлена: pip install -r requirements.txt")
        return 1
    except KeyboardInterrupt:
        print("Бот остановлен.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
