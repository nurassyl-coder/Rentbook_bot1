"""
Обработчики для работы с бронированиями
"""
import telebot
from telebot import types
from logger import log_user_action, log_error
from database import db


def handle_my_bookings(bot, message):
    """
    Обработчик кнопки "Мои бронирования"
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Viewed my bookings")
        
        # Получаем данные пользователя и реальные бронирования
        user = db.get_user_by_telegram_id(user_id)
        if not user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
            return
        
        # Получаем только активные бронирования (исключая отмененные)
        active_bookings = db.get_user_active_bookings(user['id'])
        
        if not active_bookings:
            bot.send_message(message.chat.id, "📋 Ваши бронирования:\n\nУ вас пока нет активных бронирований.")
            return
        
        for i, b in enumerate(active_bookings, 1):
            status = b.get('status', 'pending')
            title = b.get('title', 'Без названия')
            author = b.get('author', 'Без автора')
            date = (b.get('booking_date') or '')[:16]
            
            # Определяем статус и эмодзи
            if status == 'pending':
                status_text = "⏳ Ожидает подтверждения"
                kb = types.InlineKeyboardMarkup()
                kb.add(
                    types.InlineKeyboardButton(
                        text="❌ Отменить",
                        callback_data=f"cancel_booking_{b['id']}"
                    )
                )
            elif status == 'active':
                status_text = "🟢 Активная аренда"
                kb = None
            else:
                status_text = f"📊 {status}"
                kb = None
            
            text = f"{i}. **{title}** — {author}\n{status_text}\n📅 Дата: {date}"
            
            if kb:
                bot.send_message(message.chat.id, text, reply_markup=kb, parse_mode='Markdown')
            else:
                bot.send_message(message.chat.id, text, parse_mode='Markdown')
        
    except Exception as e:
        log_error(e, "handle_my_bookings")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def handle_cancel_command(bot, message):
    """
    Отмена бронирования командой: /cancel <booking_id>
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user = db.get_user_by_telegram_id(message.from_user.id)
        if not user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
            return
        
        parts = (message.text or '').split()
        if len(parts) != 2 or not parts[1].isdigit():
            bot.send_message(message.chat.id, "Использование: /cancel <id бронирования>")
            return
        
        booking_id = int(parts[1])
        booking = db.get_booking_by_id(booking_id)
        if not booking:
            bot.send_message(message.chat.id, "Бронь не найдена")
            return
        
        if booking['user_id'] != user['id']:
            bot.send_message(message.chat.id, "Это не ваша бронь")
            return
        
        if booking.get('status') == 'cancelled':
            bot.send_message(message.chat.id, "Бронь уже отменена")
            return
        
        if db.cancel_booking(booking_id):
            bot.send_message(message.chat.id, f"❎ Бронирование '{booking.get('title','книга')}' отменено. Книга снова доступна.")
        else:
            bot.send_message(message.chat.id, "Не удалось отменить бронь")
            
    except Exception as e:
        log_error(e, 'handle_cancel_command')
        bot.send_message(message.chat.id, "❌ Ошибка при отмене. Попробуйте позже.")