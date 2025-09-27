"""
Конфигурация бота RentBook
"""
import os
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

# Telegram Bot Configuration
# Требуется обязательная установка переменной окружения BOT_TOKEN (в .env)
BOT_TOKEN = os.getenv('BOT_TOKEN')

if not BOT_TOKEN:
    raise RuntimeError(
        "BOT_TOKEN не установлен. Создайте файл .env в папке проекта и задайте BOT_TOKEN=..."
    )

# Database Configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'database.db')

# Logging Configuration
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'bot.log')

# Bot Settings
ADMIN_USER_ID = os.getenv('ADMIN_USER_ID', '')
MAX_BOOKS_PER_USER = int(os.getenv('MAX_BOOKS_PER_USER', '50'))
RENTAL_PERIOD_DAYS = int(os.getenv('RENTAL_PERIOD_DAYS', '14'))

# Messages
WELCOME_MESSAGE = """
📚 Добро пожаловать в RentBook!

Этот бот поможет вам:
• Добавлять свои книги в каталог
• Искать и бронировать книги других пользователей
• Управлять арендой книг

Используйте меню ниже для навигации.
"""

HELP_MESSAGE = """
📖 Доступные команды:

/start - Начать работу с ботом
/help - Показать это сообщение
/profile - Просмотреть свой профиль
/cancel <id> - Отменить бронирование по его ID

Основные функции доступны через кнопки меню.
"""

