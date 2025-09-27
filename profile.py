"""
Обработчик профиля пользователя
"""
import telebot
from logger import log_user_action, log_error
from database import db


def handle_profile(bot, message):
    """
    Обработчик команды /profile
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Viewed profile")
        
        # Получаем данные пользователя из БД
        user = db.get_user_by_telegram_id(user_id)
        if not user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
            return
        
        # Получаем статистику пользователя
        user_books = db.get_books_by_owner(user['id'])
        user_active_bookings = db.get_user_active_bookings(user['id'])
        
        # Подсчитываем статистику по статусам
        pending_bookings = len([b for b in user_active_bookings if b['status'] == 'pending'])
        active_rentals = len([b for b in user_active_bookings if b['status'] == 'active'])
        
        profile_text = f"""
👤 Ваш профиль:

🆔 ID: {user_id}
👤 Имя: {user['first_name'] or 'Не указано'}
📧 Username: @{user['username'] or 'Не указан'}
📅 Регистрация: {user['created_at'][:10]}

📚 Книг в каталоге: {len(user_books)}
📋 Активных бронирований: {pending_bookings}
📖 Арендованных книг: {active_rentals}
        """
        
        bot.send_message(message.chat.id, profile_text)
        
    except Exception as e:
        log_error(e, "handle_profile")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def handle_profile_button(bot, message):
    """
    Обработчик кнопки "Профиль"
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    handle_profile(bot, message)