"""
Обработчик команды /start
"""
import telebot
from telebot import types
from logger import log_user_action, log_error
from database import db


def handle_start(bot, message):
    """
    Обработчик команды /start
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        username = message.from_user.username or "Unknown"
        first_name = message.from_user.first_name or ""
        last_name = message.from_user.last_name or ""
        
        log_user_action(user_id, "Started bot", f"Username: {username}")
        
        # Проверяем, есть ли пользователь в БД, если нет - создаем
        user = db.get_user_by_telegram_id(user_id)
        if not user:
            db.create_user(user_id, username, first_name, last_name)
            log_user_action(user_id, "User registered in database")
        
        # Создаем клавиатуру
        keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
        keyboard.add(
            types.KeyboardButton("📚 Мои книги"),
            types.KeyboardButton("🔍 Поиск книг")
        )
        keyboard.add(
            types.KeyboardButton("➕ Добавить книгу"),
            types.KeyboardButton("📋 Мои бронирования")
        )
        keyboard.add(
            types.KeyboardButton("ℹ️ Помощь"),
            types.KeyboardButton("👤 Профиль")
        )
        
        from config import WELCOME_MESSAGE
        bot.send_message(
            message.chat.id,
            WELCOME_MESSAGE,
            reply_markup=keyboard
        )
        
    except Exception as e:
        log_error(e, "handle_start")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )