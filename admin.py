"""
Административные функции для RentBook бота
"""
import telebot
from telebot import types
from logger import log_user_action, log_error
from database import db
from utils.keyboards import get_admin_menu, get_pagination_keyboard
from config import ADMIN_USER_ID


def is_admin(user_id: int) -> bool:
    """
    Проверить, является ли пользователь администратором
    
    Args:
        user_id (int): ID пользователя
        
    Returns:
        bool: True если пользователь администратор
    """
    return str(user_id) == ADMIN_USER_ID


def handle_admin_command(bot, message):
    """
    Обработчик команды /admin
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Accessed admin panel")
        
        keyboard = get_admin_menu()
        bot.send_message(
            message.chat.id,
            "🔧 Панель администратора\n\nВыберите действие:",
            reply_markup=keyboard
        )
        
    except Exception as e:
        log_error(e, "handle_admin_command")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_statistics(bot, message):
    """
    Показать статистику системы
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Viewed admin statistics")
        
        stats = db.get_system_statistics()
        
        stats_text = f"""
📊 Статистика системы RentBook

👥 Пользователей: {stats['total_users']}
📚 Всего книг: {stats['total_books']}
✅ Доступно книг: {stats['available_books']}
📋 Активных бронирований: {stats['active_bookings']}
📖 Активных аренд: {stats['active_rentals']}

📅 Обновлено: {message.date}
        """
        
        bot.send_message(message.chat.id, stats_text)
        
    except Exception as e:
        log_error(e, "handle_admin_statistics")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_users(bot, message):
    """
    Показать список пользователей
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Viewed admin users")
        
        # Получаем список пользователей
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT u.*, 
                   COUNT(DISTINCT b.id) as books_count,
                   COUNT(DISTINCT bk.id) as bookings_count
            FROM users u
            LEFT JOIN books b ON u.id = b.owner_id
            LEFT JOIN bookings bk ON u.id = bk.user_id
            WHERE u.is_active = 1
            GROUP BY u.id
            ORDER BY u.created_at DESC
            LIMIT 20
        """)
        
        users = cursor.fetchall()
        conn.close()
        
        if not users:
            bot.send_message(message.chat.id, "👥 Пользователи не найдены.")
            return
        
        users_text = "👥 Последние пользователи:\n\n"
        
        for user in users:
            user_dict = dict(user)
            users_text += f"🆔 ID: {user_dict['telegram_id']}\n"
            users_text += f"👤 Имя: {user_dict['first_name'] or 'Не указано'}\n"
            users_text += f"📧 Username: @{user_dict['username'] or 'Не указан'}\n"
            users_text += f"📚 Книг: {user_dict['books_count']}\n"
            users_text += f"📋 Бронирований: {user_dict['bookings_count']}\n"
            users_text += f"📅 Регистрация: {user_dict['created_at'][:10]}\n\n"
        
        bot.send_message(message.chat.id, users_text)
        
    except Exception as e:
        log_error(e, "handle_admin_users")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_moderation(bot, message):
    """
    Показать книги для модерации
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Viewed admin moderation")
        
        # Получаем последние добавленные книги
        books = db.get_all_books(limit=10)
        
        if not books:
            bot.send_message(message.chat.id, "📚 Книги не найдены.")
            return
        
        books_text = "📚 Последние добавленные книги:\n\n"
        
        for book in books:
            books_text += f"📖 {book['title']}\n"
            books_text += f"👤 Автор: {book['author']}\n"
            books_text += f"👤 Владелец: {book['first_name'] or 'Не указано'}\n"
            books_text += f"🏷️ Жанр: {book['genre'] or 'Не указан'}\n"
            books_text += f"✅ Доступна: {'Да' if book['is_available'] else 'Нет'}\n"
            books_text += f"📅 Добавлена: {book['created_at'][:16]}\n\n"
        
        bot.send_message(message.chat.id, books_text)
        
    except Exception as e:
        log_error(e, "handle_admin_moderation")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_settings(bot, message):
    """
    Показать настройки системы
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Viewed admin settings")
        
        from config import MAX_BOOKS_PER_USER, RENTAL_PERIOD_DAYS
        
        settings_text = f"""
⚙️ Настройки системы

📚 Макс. книг на пользователя: {MAX_BOOKS_PER_USER}
📅 Период аренды (дни): {RENTAL_PERIOD_DAYS}
🔧 Версия бота: 1.0
📊 Статус: Активен

Для изменения настроек обратитесь к разработчику.
        """
        
        bot.send_message(message.chat.id, settings_text)
        
    except Exception as e:
        log_error(e, "handle_admin_settings")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_broadcast(bot, message, user_flow_state):
    """
    Начать процесс массовой рассылки
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Started admin broadcast")
        
        bot.send_message(
            message.chat.id,
            "📢 Массовая рассылка\n\nВведите сообщение для отправки всем пользователям:"
        )
        
        user_flow_state[user_id] = {
            'flow': 'admin_broadcast_wait_message'
        }
        
    except Exception as e:
        log_error(e, "handle_admin_broadcast")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_broadcast_message(bot, message, user_flow_state):
    """
    Обработать сообщение для рассылки
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
    """
    try:
        user_id = message.from_user.id
        broadcast_message = message.text
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        # Подтверждение рассылки
        confirmation_text = f"""
📢 Подтверждение рассылки

Сообщение:
{broadcast_message}

Отправить всем пользователям?
        """
        
        keyboard = types.InlineKeyboardMarkup()
        keyboard.add(
            types.InlineKeyboardButton(
                text="✅ Отправить",
                callback_data=f"admin_confirm_broadcast_{hash(broadcast_message)}"
            ),
            types.InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="admin_cancel_broadcast"
            )
        )
        
        bot.send_message(message.chat.id, confirmation_text, reply_markup=keyboard)
        
        # Сохраняем сообщение в состоянии
        user_flow_state[user_id] = {
            'flow': 'admin_broadcast_confirmed',
            'message': broadcast_message
        }
        
    except Exception as e:
        log_error(e, "handle_admin_broadcast_message")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


def handle_admin_available_books(bot, message, page=1):
    """
    Показать список доступных книг с пагинацией
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        page: Номер страницы (по умолчанию 1)
    """
    try:
        user_id = message.from_user.id
        
        if not is_admin(user_id):
            bot.send_message(message.chat.id, "❌ У вас нет прав администратора.")
            return
        
        log_user_action(user_id, "Viewed admin available books")
        
        # Параметры пагинации
        books_per_page = 10
        offset = (page - 1) * books_per_page
        
        # Получаем доступные книги
        available_books = db.get_available_books(limit=books_per_page, offset=offset)
        total_count = db.get_available_books_count()
        total_pages = (total_count + books_per_page - 1) // books_per_page
        
        if not available_books:
            bot.send_message(message.chat.id, "📚 Доступные книги:\n\nНет доступных книг в системе.")
            return
        
        books_text = f"📚 Доступные книги (страница {page}/{total_pages}):\n\n"
        books_text += f"Всего доступно: {total_count} книг\n\n"
        
        for i, book in enumerate(available_books, 1):
            books_text += f"{offset + i}. **{book['title']}**\n"
            books_text += f"   👤 Автор: {book['author']}\n"
            books_text += f"   👤 Владелец: {book['first_name'] or 'Не указано'}\n"
            if book['genre']:
                books_text += f"   🏷️ Жанр: {book['genre']}\n"
            if book['year']:
                books_text += f"   📅 Год: {book['year']}\n"
            books_text += f"   📅 Добавлена: {book['created_at'][:16]}\n\n"
        
        # Создаем клавиатуру пагинации
        keyboard = types.InlineKeyboardMarkup()
        
        # Кнопки навигации
        nav_buttons = []
        if page > 1:
            nav_buttons.append(
                types.InlineKeyboardButton(
                    text="⬅️ Предыдущая",
                    callback_data=f"admin_available_books_page_{page - 1}"
                )
            )
        
        nav_buttons.append(
            types.InlineKeyboardButton(
                text=f"{page}/{total_pages}",
                callback_data="page_info"
            )
        )
        
        if page < total_pages:
            nav_buttons.append(
                types.InlineKeyboardButton(
                    text="Следующая ➡️",
                    callback_data=f"admin_available_books_page_{page + 1}"
                )
            )
        
        if nav_buttons:
            keyboard.add(*nav_buttons)
        
        # Кнопка обновления
        keyboard.add(
            types.InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data="admin_available_books_page_1"
            )
        )
        
        bot.send_message(message.chat.id, books_text, reply_markup=keyboard, parse_mode='Markdown')
        
    except Exception as e:
        log_error(e, "handle_admin_available_books")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")
