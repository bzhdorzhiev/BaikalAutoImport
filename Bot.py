import os
import logging
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

# Загружаем переменные окружения из .env
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS_STR = os.getenv("ADMIN_IDS")

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не найден в .env файле")
if not ADMIN_IDS_STR:
    raise ValueError("ADMIN_IDS не найдены в .env файле (укажите ID через запятую)")

# Преобразуем строку с ID в список целых чисел
ADMIN_IDS = [int(id.strip()) for id in ADMIN_IDS_STR.split(",") if id.strip()]

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# --- Машина состояний (FSM) ---
class OrderCar(StatesGroup):
    budget = State()           # Бюджет
    brand = State()            # Марка (с обработкой "Другое")
    color = State()            # Цвет
    body_type = State()        # Тип кузова
    steering_wheel = State()   # Руль
    transmission = State()     # Трансмиссия
    name = State()             # Имя
    phone = State()            # Телефон
    city = State()             # Город

# --- Клавиатуры ---

# Кнопка "Создать заявку" для стартового сообщения
start_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="Создать заявку")]],
    resize_keyboard=True
)

# Клавиатура для выбора бюджета
def get_budget_keyboard():
    buttons = [
        [KeyboardButton(text="до 1 млн ₽")],
        [KeyboardButton(text="до 1,5 млн ₽")],
        [KeyboardButton(text="до 2 млн ₽")],
        [KeyboardButton(text="от 2 млн ₽")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура для выбора марки
def get_brand_keyboard():
    buttons = [
        [KeyboardButton(text="Toyota"), KeyboardButton(text="Honda"), KeyboardButton(text="Volkswagen")],
        [KeyboardButton(text="Nissan"), KeyboardButton(text="Mazda"), KeyboardButton(text="Mercedes Benz")],
        [KeyboardButton(text="Skoda"), KeyboardButton(text="Subaru"), KeyboardButton(text="KIA")],
        [KeyboardButton(text="Другое")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура для выбора цвета
def get_color_keyboard():
    buttons = [
        [KeyboardButton(text="черный"), KeyboardButton(text="белый"), KeyboardButton(text="синий")],
        [KeyboardButton(text="серый"), KeyboardButton(text="красный"), KeyboardButton(text="любой")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура для типа кузова
def get_body_type_keyboard():
    buttons = [
        [KeyboardButton(text="Седан")],
        [KeyboardButton(text="Кроссовер")],
        [KeyboardButton(text="Хэтчбек")],
        [KeyboardButton(text="Универсал")],
        [KeyboardButton(text="Минивэн")],
        [KeyboardButton(text="Купе")],
        [KeyboardButton(text="Внедорожник")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура для выбора руля
def get_steering_keyboard():
    buttons = [
        [KeyboardButton(text="Правый (авто из Японии)")],
        [KeyboardButton(text="Левый (авто из Китая)")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура для выбора трансмиссии
def get_transmission_keyboard():
    buttons = [
        [KeyboardButton(text="АКПП")],
        [KeyboardButton(text="МКПП")]
    ]
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

# Клавиатура с командой отмены
cancel_keyboard = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="/cancel")]],
    resize_keyboard=True
)

# --- Команды и обработчики ---

@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "👋 Добро пожаловать! Я помогу собрать заявку на подбор автомобиля из Японии.\n"
        "Для создания заявки используйте команду /new_order или нажмите кнопку ниже.",
        reply_markup=start_keyboard
    )

@dp.message(F.text == "Создать заявку")
async def handle_create_order_button(message: Message, state: FSMContext):
    await cmd_new_order(message, state)

@dp.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "❌ Заполнение заявки отменено.\n"
        "Чтобы начать заново, введите /new_order",
        reply_markup=start_keyboard
    )

@dp.message(Command("new_order"))
async def cmd_new_order(message: Message, state: FSMContext):
    await state.set_state(OrderCar.budget)
    await message.answer(
        "🚗 Давайте соберем заявку!\n\n"
        "Шаг 1 из 9: Выберите ваш бюджет (в рублях):",
        reply_markup=get_budget_keyboard()
    )

# --- Обработчики состояний ---

# Шаг 1: Бюджет
@dp.message(OrderCar.budget)
async def process_budget(message: Message, state: FSMContext):
    valid_options = ["до 1 млн ₽", "до 1,5 млн ₽", "до 2 млн ₽", "от 2 млн ₽"]
    if message.text not in valid_options:
        await message.answer(
            "Пожалуйста, выберите бюджет, используя кнопки ниже:",
            reply_markup=get_budget_keyboard()
        )
        return
    await state.update_data(budget=message.text)
    await state.set_state(OrderCar.brand)
    await message.answer(
        "Шаг 2 из 9: Выберите марку автомобиля (или нажмите 'Другое', чтобы ввести свою):",
        reply_markup=get_brand_keyboard()
    )

# Шаг 2: Марка (обработка и кнопок, и ручного ввода)
@dp.message(OrderCar.brand)
async def process_brand(message: Message, state: FSMContext):
    # Получаем данные состояния, чтобы понять, не ждём ли мы ввод своей марки
    data = await state.get_data()
    waiting_for_custom = data.get("waiting_for_custom_brand", False)

    if waiting_for_custom:
        # Это второй шаг: пользователь вводит свою марку после нажатия "Другое"
        await state.update_data(brand=message.text, waiting_for_custom_brand=False)
        await state.set_state(OrderCar.color)
        await message.answer(
            "Шаг 3 из 9: Выберите цвет (или введите свой):",
            reply_markup=get_color_keyboard()
        )
    else:
        # Первый шаг: пользователь выбирает из кнопок
        if message.text == "Другое":
            # Запоминаем, что следующий ответ будет своей маркой
            await state.update_data(waiting_for_custom_brand=True)
            await message.answer(
                "Введите желаемую марку автомобиля:",
                reply_markup=cancel_keyboard  # убираем клавиатуру марок
            )
        elif message.text in ["Toyota", "Honda", "Volkswagen", "Nissan", "Mazda", "Mercedes Benz", "Skoda", "Subaru", "KIA"]:
            await state.update_data(brand=message.text)
            await state.set_state(OrderCar.color)
            await message.answer(
                "Шаг 3 из 9: Выберите цвет (или введите свой):",
                reply_markup=get_color_keyboard()
            )
        else:
            # Если нажали что-то другое (не кнопку), просим выбрать из кнопок
            await message.answer(
                "Пожалуйста, выберите марку из кнопок или нажмите 'Другое' для ввода своей.",
                reply_markup=get_brand_keyboard()
            )

# Шаг 3: Цвет
@dp.message(OrderCar.color)
async def process_color(message: Message, state: FSMContext):
    await state.update_data(color=message.text)
    await state.set_state(OrderCar.body_type)
    await message.answer(
        "Шаг 4 из 9: Выберите тип кузова:",
        reply_markup=get_body_type_keyboard()
    )

# Шаг 4: Тип кузова
@dp.message(OrderCar.body_type)
async def process_body_type(message: Message, state: FSMContext):
    await state.update_data(body_type=message.text)
    await state.set_state(OrderCar.steering_wheel)
    await message.answer(
        "Шаг 5 из 9: Какой руль должен быть?",
        reply_markup=get_steering_keyboard()
    )

# Шаг 5: Руль
@dp.message(OrderCar.steering_wheel)
async def process_steering(message: Message, state: FSMContext):
    await state.update_data(steering_wheel=message.text)
    await state.set_state(OrderCar.transmission)
    await message.answer(
        "Шаг 6 из 9: Выберите тип трансмиссии:",
        reply_markup=get_transmission_keyboard()
    )

# Шаг 6: Трансмиссия
@dp.message(OrderCar.transmission)
async def process_transmission(message: Message, state: FSMContext):
    await state.update_data(transmission=message.text)
    await state.set_state(OrderCar.name)
    await message.answer(
        "Шаг 7 из 9: Укажите ваше имя (как к вам обращаться):",
        reply_markup=cancel_keyboard
    )

# Шаг 7: Имя
@dp.message(OrderCar.name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(OrderCar.phone)
    await message.answer(
        "Шаг 8 из 9: Укажите номер телефона для связи (например: +7XXXXXXXXXX):",
        reply_markup=cancel_keyboard
    )

# Шаг 8: Телефон
@dp.message(OrderCar.phone)
async def process_phone(message: Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await state.set_state(OrderCar.city)
    await message.answer(
        "Шаг 9 из 9: Укажите ваш город для доставки автомобиля:",
        reply_markup=cancel_keyboard
    )

# Шаг 9: Город (финал)
@dp.message(OrderCar.city)
async def process_city(message: Message, state: FSMContext):
    await state.update_data(city=message.text)

    # Получаем все данные
    user_data = await state.get_data()
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name

    # Формируем текст заявки для администратора
    order_text = (
        f"✅ **Новая заявка на авто!**\n\n"
        f"👤 **Клиент (TG):** {full_name}\n"
        f"🆔 **ID:** `{user_id}`\n"
        f"📞 **Username:** @{username if username else 'Не указан'}\n\n"
        f"📋 **Контактные данные:**\n"
        f"👤 **Имя:** {user_data.get('name')}\n"
        f"📱 **Телефон:** {user_data.get('phone')}\n"
        f"🏙 **Город доставки:** {user_data.get('city')}\n\n"
        f"🚘 **Параметры авто:**\n"
        f"💰 **Бюджет:** {user_data.get('budget')}\n"
        f"🏷 **Марка:** {user_data.get('brand')}\n"
        f"🎨 **Цвет:** {user_data.get('color')}\n"
        f"🚘 **Кузов:** {user_data.get('body_type')}\n"
        f"🔄 **Руль:** {user_data.get('steering_wheel')}\n"
        f"⚙️ **Трансмиссия:** {user_data.get('transmission')}\n"
    )

    # Текст для клиента
    client_text = (
        "✅ **Спасибо! Ваша заявка принята!**\n\n"
        "В ближайшее время с вами свяжется наш специалист.\n"
        "Вот данные, которые вы указали:\n"
        f"👤 **Имя:** {user_data.get('name')}\n"
        f"📱 **Телефон:** {user_data.get('phone')}\n"
        f"🏙 **Город доставки:** {user_data.get('city')}\n"
        f"💰 **Бюджет:** {user_data.get('budget')}\n"
        f"🏷 **Марка:** {user_data.get('brand')}\n"
        f"🎨 **Цвет:** {user_data.get('color')}\n"
        f"🚘 **Кузов:** {user_data.get('body_type')}\n"
        f"🔄 **Руль:** {user_data.get('steering_wheel')}\n"
        f"⚙️ **Трансмиссия:** {user_data.get('transmission')}\n\n"
        "Если хотите оставить дополнительный комментарий, просто напишите его сюда — он будет передан менеджеру."
    )

    # Отправка всем администраторам
    try:
        admin_keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="📞 Позвонить", callback_data=f"call_{user_id}")],
            [types.InlineKeyboardButton(text="💬 Написать в TG", url=f"tg://user?id={user_id}")]
        ])
        for admin_id in ADMIN_IDS:
            await bot.send_message(admin_id, order_text, parse_mode="Markdown", reply_markup=admin_keyboard)
        await message.answer(client_text, parse_mode="Markdown", reply_markup=start_keyboard)
    except Exception as e:
        await message.answer("Произошла ошибка при отправке заявки администратору. Попробуйте позже.")
        logging.error(f"Не удалось отправить сообщение админам: {e}")

    await state.clear()

# Обработка нажатий на инлайн-кнопки для админа
@dp.callback_query(F.data.startswith("call_"))
async def process_call_callback(callback: types.CallbackQuery):
    await callback.answer("Свяжитесь с клиентом по номеру (если он указан) или напишите в Telegram.", show_alert=True)

# --- Обработчик сообщений вне состояний (комментарии после заявки) ---
@dp.message(F.text, StateFilter(None))
async def handle_comment(message: Message, state: FSMContext):
    # Пропускаем команды (они уже обработаны выше)
    if message.text.startswith('/'):
        return

    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name

    # Пересылаем сообщение всем администраторам как комментарий
    comment_text = (
        f"💬 **Комментарий от клиента**\n\n"
        f"👤 {full_name}\n"
        f"🆔 `{user_id}`\n"
        f"📞 @{username if username else 'Не указан'}\n\n"
        f"Сообщение:\n{message.text}"
    )

    try:
        admin_keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="💬 Ответить", url=f"tg://user?id={user_id}")]
        ])
        for admin_id in ADMIN_IDS:
            await bot.send_message(admin_id, comment_text, parse_mode="Markdown", reply_markup=admin_keyboard)
        await message.answer("✅ Ваш комментарий передан менеджеру. Если хотите оставить еще один, просто напишите.")
    except Exception as e:
        logging.error(f"Ошибка при пересылке комментария: {e}")
        await message.answer("Не удалось отправить комментарий. Попробуйте позже или свяжитесь напрямую.")

# Запуск бота
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())