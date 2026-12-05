import os
import asyncio
import logging
import threading
from flask import Flask
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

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

# --- СОСТОЯНИЯ ---
class FitStates(StatesGroup):
    goal = State()
    level = State()
    place = State()

# --- СТАРТ ---
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    builder = InlineKeyboardBuilder()
    builder.button(text="🔥 Похудеть", callback_data="goal_lose")
    builder.button(text="💪 Набрать массу", callback_data="goal_gain")
    builder.button(text="⚖️ Поддерживать форму", callback_data="goal_keep")
    builder.adjust(1)
    
    await message.answer(
        f"Привет, {message.from_user.first_name}! 👋\n"
        "Я твой личный фитнес-тренер. Подберу план тренировок специально под тебя.\n\n"
        "Какая у тебя цель?",
        reply_markup=builder.as_markup()
    )

# --- ВЫБОР ЦЕЛИ ---
@dp.callback_query(F.data.startswith("goal_"))
async def choose_goal(callback: types.CallbackQuery, state: FSMContext):
    goal = callback.data.split("_")[1]
    await state.update_data(goal=goal)
    await state.set_state(FitStates.level)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🌱 Новичок (ни разу не тренировался)", callback_data="level_beginner")
    builder.button(text="🏃 Средний (тренируюсь иногда)", callback_data="level_middle")
    builder.adjust(1)
    
    await callback.message.edit_text(
        "Отлично! А какой у тебя уровень подготовки?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

# --- ВЫБОР УРОВНЯ ---
@dp.callback_query(F.data.startswith("level_"))
async def choose_level(callback: types.CallbackQuery, state: FSMContext):
    level = callback.data.split("_")[1]
    await state.update_data(level=level)
    await state.set_state(FitStates.place)
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🏠 Дома", callback_data="place_home")
    builder.button(text="🏋️‍♂️ В зале", callback_data="place_gym")
    builder.adjust(2)
    
    await callback.message.edit_text(
        "Понял! А где ты планируешь тренироваться?",
        reply_markup=builder.as_markup()
    )
    await callback.answer()

# --- ВЫБОР МЕСТА И ВЫДАЧА ПЛАНА ---
@dp.callback_query(F.data.startswith("place_"))
async def choose_place(callback: types.CallbackQuery, state: FSMContext):
    place = callback.data.split("_")[1]
    data = await state.get_data()
    goal = data.get("goal")
    level = data.get("level")
    
    plan = ""
    
    if level == "beginner":
        if goal == "lose":
            plan = "🏃‍♂️ **Твой план для похудения (Новичок):**\n\n1. Приседания — 3 подхода по 10 раз.\n2. Отжимания с колен — 3 подхода по 8 раз.\n3. Планка — 3 подхода по 20 секунд.\n\n+ 30 минут быстрой ходьбы каждый день."
        elif goal == "gain":
            plan = "💪 **Твой план для набора массы (Новичок):**\n\n1. Отжимания от пола — 3 подхода по 10 раз.\n2. Выпады на месте — 3 подхода по 10 раз на каждую ногу.\n3. Подтягивания (если есть турник) — 3 подхода по 3 раза.\n\n+ Ешь больше белка (мясо, яйца, творог)."
        else:
            plan = "⚖️ **Твой план для тонуса (Новичок):**\n\n1. Планка — 3 подхода по 30 секунд.\n2. Приседания — 3 подхода по 15 раз.\n3. Скручивания на пресс — 3 подхода по 15 раз.\n\n+ Старайся проходить 10 000 шагов в день."
            
    else:
        if place == "home":
            plan = "🏠 **Твой план (Средний, Дома):**\n\n1. Бёрпи — 3 подхода по 15 раз.\n2. Отжимания от пола — 3 подхода по 20 раз.\n3. Приседания с прыжком — 3 подхода по 20 раз.\n4. Планка — 3 подхода по 60 секунд."
        else:
            plan = "🏋️‍♂️ **Твой план (Средний, В зале):**\n\n1. Жим штанги лежа — 4 подхода по 10 раз.\n2. Становая тяга — 4 подхода по 8 раз.\n3. Тяга штанги в наклоне — 4 подхода по 10 раз.\n4. Приседания со штангой — 4 подхода по 10 раз."
    
    builder = InlineKeyboardBuilder()
    builder.button(text="🔄 Подобрать заново", callback_data="restart_fit")
    
    await callback.message.edit_text(plan, reply_markup=builder.as_markup(), parse_mode="Markdown")
    await callback.answer()
    await state.clear()

# --- ПЕРЕЗАПУСК ---
@dp.callback_query(F.data == "restart_fit")
async def restart_fit(callback: types.CallbackQuery, state: FSMContext):
    await cmd_start(callback.message, state)
    await callback.answer()

# --- ГЛАВНАЯ ФУНКЦИЯ ЗАПУСКА ---
async def main():
    print("Фитнес-бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    # 1. Запускаем веб-сервер в отдельном потоке (чтобы Render видел порт)
    threading.Thread(target=run_web, daemon=True).start()
    
    # 2. Запускаем бота
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
