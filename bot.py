import asyncio
import logging
import os
import random

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from dotenv import load_dotenv

from ai import ask_ai, clear_history

load_dotenv()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ["BOT_TOKEN"]

bot = Bot(BOT_TOKEN)
dp = Dispatcher()

# Oddiy xotira (bot qayta ishga tushsa o'chib ketadi)
mode: dict[int, str] = {}          # user_id -> "ai" | "guess"
secret: dict[int, int] = {}        # user_id -> yashirin son
tries: dict[int, int] = {}         # user_id -> urinishlar soni


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 AI bilan suhbat", callback_data="mode:ai")],
        [InlineKeyboardButton(text="🎮 O'yinlar", callback_data="games")],
    ])


def games_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔢 Sonni top", callback_data="game:guess")],
        [InlineKeyboardButton(text="✊ Tosh-qaychi-qog'oz", callback_data="game:rps")],
        [InlineKeyboardButton(text="🎲 Zar tashlash", callback_data="game:dice")],
        [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="menu")],
    ])


def rps_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✊ Tosh", callback_data="rps:rock"),
        InlineKeyboardButton(text="✌️ Qaychi", callback_data="rps:scissors"),
        InlineKeyboardButton(text="✋ Qog'oz", callback_data="rps:paper"),
    ]])


@dp.message(CommandStart())
async def start(m: Message):
    mode.pop(m.from_user.id, None)
    await m.answer("Salom! Nima qilamiz?", reply_markup=main_menu())


@dp.message(Command("stop"))
async def stop(m: Message):
    mode.pop(m.from_user.id, None)
    await m.answer("Rejim to'xtatildi. Menyu:", reply_markup=main_menu())


@dp.message(Command("clear"))
async def clear(m: Message):
    clear_history(m.from_user.id)
    await m.answer("AI suhbat tarixi tozalandi.")


@dp.callback_query(F.data == "menu")
async def cb_menu(c: CallbackQuery):
    mode.pop(c.from_user.id, None)
    await c.message.edit_text("Nima qilamiz?", reply_markup=main_menu())
    await c.answer()


@dp.callback_query(F.data == "games")
async def cb_games(c: CallbackQuery):
    await c.message.edit_text("Qaysi o'yinni o'ynaymiz?", reply_markup=games_menu())
    await c.answer()


@dp.callback_query(F.data == "mode:ai")
async def cb_ai(c: CallbackQuery):
    mode[c.from_user.id] = "ai"
    await c.message.answer("🤖 AI rejimi yoqildi. Savolingizni yozing. Chiqish: /stop")
    await c.answer()


@dp.callback_query(F.data == "game:guess")
async def cb_guess(c: CallbackQuery):
    uid = c.from_user.id
    mode[uid] = "guess"
    secret[uid] = random.randint(1, 100)
    tries[uid] = 0
    await c.message.answer("🔢 1 dan 100 gacha son o'yladim. Toping! Chiqish: /stop")
    await c.answer()


@dp.callback_query(F.data == "game:rps")
async def cb_rps(c: CallbackQuery):
    await c.message.answer("Tanlang:", reply_markup=rps_menu())
    await c.answer()


@dp.callback_query(F.data.startswith("rps:"))
async def cb_rps_play(c: CallbackQuery):
    names = {"rock": "✊ Tosh", "scissors": "✌️ Qaychi", "paper": "✋ Qog'oz"}
    beats = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
    you = c.data.split(":")[1]
    bot_choice = random.choice(list(names))
    if you == bot_choice:
        result = "Durang 🤝"
    elif beats[you] == bot_choice:
        result = "Siz yutdingiz! 🎉"
    else:
        result = "Men yutdim! 😎"
    await c.message.answer(
        f"Siz: {names[you]}\nBot: {names[bot_choice]}\n\n{result}",
        reply_markup=rps_menu(),
    )
    await c.answer()


@dp.callback_query(F.data == "game:dice")
async def cb_dice(c: CallbackQuery):
    await c.message.answer_dice(emoji="🎲")
    await c.answer()


@dp.message(F.text)
async def on_text(m: Message):
    uid = m.from_user.id
    current = mode.get(uid)

    if current == "guess":
        if not m.text.strip().isdigit():
            await m.answer("Iltimos, son yozing (1-100).")
            return
        n = int(m.text.strip())
        tries[uid] += 1
        if n == secret[uid]:
            await m.answer(f"🎉 To'g'ri! {tries[uid]} urinishda topdingiz.", reply_markup=main_menu())
            mode.pop(uid, None)
        elif n < secret[uid]:
            await m.answer("⬆️ Kattaroq son.")
        else:
            await m.answer("⬇️ Kichikroq son.")
        return

    if current == "ai":
        await bot.send_chat_action(m.chat.id, "typing")
        await m.answer(await ask_ai(uid, m.text))
        return

    await m.answer("Menyudan tanlang:", reply_markup=main_menu())


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
