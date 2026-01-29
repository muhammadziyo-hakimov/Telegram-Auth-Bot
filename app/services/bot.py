from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from fastapi import status
import asyncio
import httpx
from datetime import datetime

from .logger import get_logger
from app.settings import settings

logger = get_logger(__name__)

bot = Bot(token=str(settings.BOT_TOKEN))
dp = Dispatcher()

@dp.message(CommandStart())
async def handle_start(message: Message):
    chat_id = str(message.from_user.id)
    url = f"{settings.HOST}/api/v1/users/check-user/{chat_id}"

    async with httpx.AsyncClient() as client:
        user = await client.get(url=url)

        if user.status_code == status.HTTP_200_OK:
            await message.answer(text="<b>You are already Registered | Siz Ro'yhatdan o'tgansiz</b> \n<i>Use /login to get a new code </i>\n <i>Yangi kod olish uchun /login yozing</i>", parse_mode='HTML')
            return
    
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
        [KeyboardButton(text="📞 Yuborish | Send", request_contact=True)]
    ],
    resize_keyboard=True
    )

    text = f"""🇺🇿
Salom {message.from_user.first_name} 👋

⬇ Telefon raqamingizni yuborish uchun tugmani bosing
🇺🇸
Hi {message.from_user.first_name} 👋

⬇ Click the button to send your phone number"""

    await message.answer(text=text, reply_markup=keyboard)


@dp.message(F.contact)
async def handle_contact(message: Message):
    chat_id = message.from_user.id
    phone_number = message.contact.phone_number
    
    if not phone_number.startswith("+"):
        phone_number = "+"+phone_number

    first_name = message.from_user.first_name
    last_name = message.from_user.last_name if message.from_user.last_name is not None else f"last_{chat_id}"
    username = message.from_user.username if message.from_user.username is not None else f"username_{chat_id}"

    url = f"{settings.HOST}/api/v1/users/register"

    body = {
        "first_name": first_name,
        "last_name": last_name,
        "username": username,
        "chat_id": str(chat_id),
        "phone_number": phone_number
    }

    async with httpx.AsyncClient() as client:
        resp = await client.post(url=url, json=body)
        if resp.status_code == status.HTTP_200_OK:
            code = resp.json().get("code")
            text = f"<b>Muvaffaqqiyatli ro'yxatdan o'tdingiz.</b> \n<i>Sizning kodingiz:</i> <code>{code}</code>"
            await message.answer(text=text, parse_mode='HTML', reply_markup=ReplyKeyboardRemove())


@dp.message(Command("login"))
async def handle_login(message: Message):
    chat_id = message.from_user.id
    url = f"{settings.HOST}/api/v1/users/check-otp/{chat_id}"

    async with httpx.AsyncClient() as client:
        resp = await client.get(url=url)
        if resp.status_code == status.HTTP_200_OK:
            data = resp.json()

            if data.get("status") == "old":
                expire_time = datetime.fromisoformat(data['otp']['expired_at']) - datetime.utcnow()
                text = f"<b>Eski kodingiz hali kuchda</b> \n<i>Yana {expire_time.seconds} sekund amal qiladi</i>"
            elif data.get("status") == "new":
                code = data['otp']['code']
                text = f"<i>Yangi kodingiz:</i> <code>{code}</code>"
            else:
                text = f"<b>❗️Siz hali ro'yxatdan o'tmagansiz</b> \n Ro'yhatdan o'tish uchun /start ni kiriting"
            
            await message.answer(text=text, parse_mode="HTML")




async def main():
    await dp.start_polling(bot)
    logger.info("Bot started successfully.")


if __name__ == "__main__":
    asyncio.run(main())
