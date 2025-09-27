"""
Обработчики для работы с арендой книг
"""
import telebot
from telebot import types
from datetime import datetime, timedelta
from logger import log_user_action, log_error
from database import db
from utils.keyboards import get_confirmation_keyboard


def handle_start_rental(bot, message, booking_id):
    """
    Начать процесс аренды книги
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        booking_id (int): ID бронирования
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Starting rental process", f"Booking ID: {booking_id}")
        
        # Получаем данные бронирования
        booking = db.get_booking_by_id(booking_id)
        if not booking:
            bot.send_message(message.chat.id, "❌ Бронирование не найдено.")
            return
        
        # Получаем данные книги
        book = db.get_book_by_id(booking['book_id'])
        if not book:
            bot.send_message(message.chat.id, "❌ Книга не найдена.")
            return
        
        # Проверяем, что пользователь является владельцем книги
        owner = db.get_user_by_telegram_id(user_id)
        if not owner or owner['id'] != book['owner_id']:
            bot.send_message(message.chat.id, "❌ Вы не являетесь владельцем этой книги.")
            return
        
        # Получаем данные арендатора
        renter = db.get_user_by_telegram_id(booking['user_id'])
        if not renter:
            bot.send_message(message.chat.id, "❌ Арендатор не найден.")
            return
        
        rental_info = f"""
📖 Начать аренду книги:

📚 Книга: {book['title']}
👤 Автор: {book['author']}
🔍 Арендатор: {renter.get('first_name', 'Не указано')} (@{renter.get('username', 'без username')})
📅 Дата бронирования: {booking['booking_date'][:16]}
⏰ Срок аренды: 14 дней

Подтвердить начало аренды?
        """
        
        keyboard = get_confirmation_keyboard("start_rental", booking_id)
        bot.send_message(message.chat.id, rental_info, reply_markup=keyboard)
        
    except Exception as e:
        log_error(e, "handle_start_rental")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_confirm_start_rental(bot, call, booking_id):
    """
    Подтвердить начало аренды
    
    Args:
        bot: Экземпляр бота
        call: Callback query
        booking_id (int): ID бронирования
    """
    try:
        user_id = call.from_user.id
        log_user_action(user_id, "Confirmed rental start", f"Booking ID: {booking_id}")
        
        # Получаем данные бронирования
        booking = db.get_booking_by_id(booking_id)
        if not booking:
            bot.answer_callback_query(call.id, "Бронирование не найдено")
            return
        
        # Получаем данные книги
        book = db.get_book_by_id(booking['book_id'])
        if not book:
            bot.answer_callback_query(call.id, "Книга не найдена")
            return
        
        # Создаем запись аренды
        start_date = datetime.now()
        end_date = start_date + timedelta(days=14)
        
        rental_id = db.create_rental(
            book_id=book['id'],
            renter_id=booking['user_id'],
            owner_id=book['owner_id'],
            start_date=start_date,
            end_date=end_date,
            notes=f"Аренда начата из бронирования #{booking_id}"
        )
        
        # Обновляем статус бронирования
        db.update_booking_status(booking_id, 'active')
        
        # Уведомляем арендатора
        try:
            bot.send_message(
                booking['user_id'],
                f"🎉 Аренда начата!\n\n"
                f"📚 Книга: {book['title']}\n"
                f"📅 Начало: {start_date.strftime('%d.%m.%Y %H:%M')}\n"
                f"📅 Возврат до: {end_date.strftime('%d.%m.%Y %H:%M')}\n"
                f"🆔 ID аренды: {rental_id}"
            )
        except Exception as e:
            log_error(e, "notify_renter_rental_start")
        
        bot.answer_callback_query(call.id, "✅ Аренда начата!")
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text="✅ Аренда успешно начата!\n\nАрендатор уведомлен.",
            reply_markup=None
        )
        
    except Exception as e:
        log_error(e, "handle_confirm_start_rental")
        bot.answer_callback_query(call.id, "❌ Ошибка при начале аренды")


def handle_complete_rental(bot, message, rental_id):
    """
    Завершить аренду книги
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        rental_id (int): ID аренды
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Completing rental", f"Rental ID: {rental_id}")
        
        # Получаем данные аренды
        rental = db.get_rental_by_id(rental_id)
        if not rental:
            bot.send_message(message.chat.id, "❌ Аренда не найдена.")
            return
        
        # Проверяем, что пользователь является владельцем книги
        owner = db.get_user_by_telegram_id(user_id)
        if not owner or owner['id'] != rental['owner_id']:
            bot.send_message(message.chat.id, "❌ Вы не являетесь владельцем этой книги.")
            return
        
        # Завершаем аренду
        success = db.complete_rental(rental_id)
        
        if success:
            # Уведомляем арендатора
            try:
                bot.send_message(
                    rental['renter_id'],
                    f"📚 Книга возвращена!\n\n"
                    f"📖 Название: {rental.get('title', 'Не указано')}\n"
                    f"📅 Дата возврата: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n\n"
                    f"Спасибо за использование RentBook! 📖✨"
                )
            except Exception as e:
                log_error(e, "notify_renter_rental_complete")
            
            bot.send_message(message.chat.id, "✅ Аренда успешно завершена!")
        else:
            bot.send_message(message.chat.id, "❌ Не удалось завершить аренду.")
        
    except Exception as e:
        log_error(e, "handle_complete_rental")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_my_rentals(bot, message):
    """
    Показать аренду пользователя
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Viewed my rentals")
        
        user = db.get_user_by_telegram_id(user_id)
        if not user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
            return
        
        # Получаем аренду как арендатор
        rentals_as_renter = db.get_user_rentals(user['id'], as_renter=True)
        
        # Получаем аренду как владелец
        rentals_as_owner = db.get_user_rentals(user['id'], as_renter=False)
        
        if not rentals_as_renter and not rentals_as_owner:
            bot.send_message(message.chat.id, "📋 У вас пока нет аренды книг.")
            return
        
        response = "📋 Ваша аренда:\n\n"
        
        if rentals_as_renter:
            response += "📖 Арендованные книги:\n"
            for rental in rentals_as_renter[:5]:  # Показываем только последние 5
                status_emoji = "🟢" if rental['status'] == 'active' else "✅" if rental['status'] == 'completed' else "⏸️"
                response += f"{status_emoji} {rental['title']} — {rental['author']}\n"
                response += f"   Статус: {rental['status']}\n"
                response += f"   Начало: {rental['start_date'][:16]}\n"
                if rental['end_date']:
                    response += f"   До: {rental['end_date'][:16]}\n"
                response += "\n"
        
        if rentals_as_owner:
            response += "\n📚 Ваши книги в аренде:\n"
            for rental in rentals_as_owner[:5]:  # Показываем только последние 5
                status_emoji = "🟢" if rental['status'] == 'active' else "✅" if rental['status'] == 'completed' else "⏸️"
                response += f"{status_emoji} {rental['title']} — {rental['author']}\n"
                response += f"   Арендатор: {rental.get('first_name', 'Не указано')}\n"
                response += f"   Статус: {rental['status']}\n"
                response += f"   Начало: {rental['start_date'][:16]}\n"
                if rental['end_date']:
                    response += f"   До: {rental['end_date'][:16]}\n"
                response += "\n"
        
        bot.send_message(message.chat.id, response)
        
    except Exception as e:
        log_error(e, "handle_my_rentals")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")
