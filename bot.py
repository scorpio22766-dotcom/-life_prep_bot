import os
import asyncio
import logging
import threading
from flask import Flask
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# --- ВЕБ-СЕРВЕР (Заглушка для Render) ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- КАТАЛОГ УСЛУГ (ТУТ ТВОИ КАРТИНКИ) ---
SERVICES = {
    "manicure": {
        "name": "💅 Маникюр",
        "photo": "347470478098818.jpeg",  # <--- Твоя картинка маникюра
        "price": "1500 руб.",
        "time": "1 час",
        "desc": "Классический маникюр с покрытием гель-лак."
    },
    "lips": {
        "name": "💉 Увеличение губ",
        "photo": "beautiful-woman-lips-with-fashion-sangria-vine-color-lipstick-makeup-cosmetic-fashion-makeup-concept-beauty-lip-visage-passionate-kiss-female-sexy-open-mouth.jpg",  # <--- Твоя картинка губ
        "price": "15 000 руб.",
        "time": "40 минут",
        "desc": "Увеличение губ препаратами на основе гиалуроновой кислоты."
    }
}

# --- ГЛАВНОЕ МЕНЮ ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    builder = InlineKeyboardBuilder()
    for key, item in SERVICES.items():
        builder.button(text=item["name"], callback_data=f"service_{key}")
    builder.adjust(1)
    
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n"
        "Добро пожаловать в наш салон красоты.\n"
        "Выбери услугу:",
        reply_markup=builder.as_markup()
    )

# --- ВЫВОД УСЛУГИ С ФОТО ---
@dp.callback_query(F.data.startswith("service_"))
async def show_service(callback: types.CallbackQuery):
    service_key = callback.data.split("_")[1]
    service = SERVICES.get(service_key)
    
    text = (
        f"✨ **{service['name']}** ✨\n\n"
        f"{service['desc']}\n\n"
        f"💰 **Цена:** {service['price']}\n"
        f"⏳ **Длительность:** {service['time']}"
    )
    
    builder = InlineKeyboardBuilder()
    builder.button(text="📝 Записаться", callback_data=f"book_{service_key}")
    builder.button(text="⬅️ Назад", callback_data="back_to_menu")
    builder.adjust(1)
    
    # Проверяем, существует ли файл, чтобы бот не упал, если картинка не докачалась
    photo_path = service["photo"]
    try:
        if os.path.exists(photo_path):
            photo_file = FSInputFile(photo_path)
            await callback.message.delete()
            await callback.message.answer_photo(
                photo=photo_file,
                caption=text,
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
        else:
            # Если файла нет, отправляем просто текст
            await callback.message.delete()
            await callback.message.answer(
                text + "\n\n(Картинка временно недоступна)",
                reply_markup=builder.as_markup(),
                parse_mode="Markdown"
            )
    except Exception as e:
        logging.error(f"Ошибка при отправке фото: {e}")
        await callback.message.answer(text, reply_markup=builder.as_markup(), parse_mode="Markdown")
        
    await callback.answer()

# --- КНОПКА ЗАПИСИ ---
@dp.callback_query(F.data.startswith("book_"))
async def book_service(callback: types.CallbackQuery):
    service_key = callback.data.split("_")[1]
    service_name = SERVICES[service_key]["name"]
    
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ В меню", callback_data="back_to_menu")
    
    await callback.message.edit_caption(
        caption=f"Отлично! Ты выбрал(а) *{service_name}*.\n\n"
                "Чтобы записаться, напиши нам свой номер телефона или имя. Мы свяжемся с тобой! 👇",
        reply_markup=builder.as_markup(),
        parse_mode="Markdown"
    )
    await callback.answer("Заявка принята!")

# --- НАЗАД В МЕНЮ ---
@dp.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: types.CallbackQuery):
    builder = InlineKeyboardBuilder()
    for key, item in SERVICES.items():
        builder.button(text=item["name"], callback_data=f"service_{key}")
    builder.adjust(1)
    
    await callback.message.delete()
    await callback.message.answer(
        "Выбери услугу:",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

# --- ЗАПУСК ---
async def main():
    print("Бот-каталог с картинками запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
