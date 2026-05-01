import asyncio
import os
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

import aiosqlite

TOKEN = os.getenv("TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

DB_NAME = "bot.db"

# ------------------ КНОПКИ ------------------

kb_yes_no = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="ДА"), KeyboardButton(text="НЕТ")]
    ],
    resize_keyboard=True
)

# ------------------ БАЗА ------------------

async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            streak INTEGER DEFAULT 0,
            total_chars INTEGER DEFAULT 0,
            last_date TEXT
        )
        """)
        await db.commit()

# ------------------ START ------------------

@dp.message(Command("start"))
async def start(message: types.Message):
    user_id = message.from_user.id

    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT name FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()

        if row is None:
            await db.execute(
                "INSERT INTO users (user_id) VALUES (?)",
                (user_id,)
            )
            await db.commit()

            await message.answer("Привет! Как тебя зовут?")
        else:
            await message.answer(f"С возвращением, {row[0]}! Писал(а) вчера?", reply_markup=kb_yes_no)

# ------------------ ИМЯ ------------------

@dp.message()
async def handle_message(message: types.Message):
    user_id = message.from_user.id
    text = message.text

    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute("SELECT name FROM users WHERE user_id=?", (user_id,))
        row = await cur.fetchone()

        # если имя ещё не задано
        if row and row[0] is None:
            await db.execute(
                "UPDATE users SET name=? WHERE user_id=?",
                (text, user_id)
            )
            await db.commit()

            await message.answer(
                f"Отлично, {text}! Писал(а) вчера?",
                reply_markup=kb_yes_no
            )
            return

        # если ответ ДА
        if text == "ДА":
            await message.answer("Сколько знаков ты написал(а)? (введи число)")
            return

        # если ответ НЕТ
        if text == "НЕТ":
            await update_streak(user_id, wrote=False)
            await message.answer("Окей, зафиксировал день без письма.")
            return

        # если пользователь вводит число (знаки)
        if text.isdigit():
            chars = int(text)
            await update_streak(user_id, wrote=True, chars=chars)
            await message.answer(f"Отлично! Зафиксировано {chars} знаков ✍️")
            return

        await message.answer("Я не понял 🙃 Используй кнопки ДА / НЕТ")

# ------------------ ЛОГИКА СТРИКА ------------------

async def update_streak(user_id: int, wrote: bool, chars: int = 0):
    today = datetime.now().date().isoformat()

    async with aiosqlite.connect(DB_NAME) as db:
        cur = await db.execute(
            "SELECT streak, total_chars, last_date FROM users WHERE user_id=?",
            (user_id,)
        )
        row = await cur.fetchone()

        if not row:
            return

        streak, total, last_date = row

        if wrote:
            if last_date == (datetime.now().date() - timedelta(days=1)).isoformat():
                streak += 1
            else:
                streak = 1

            total += chars
        else:
            streak = 0

        await db.execute("""
            UPDATE users
            SET streak=?, total_chars=?, last_date=?
            WHERE user_id=?
        """, (streak, total, today, user_id))

        await db.commit()

# ------------------ MAIN ------------------

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
