"""
Основной файл RentBook Telegram бота
"""
import telebot
from telebot import types
import sys
import os
import fcntl
import signal
import time
from requests.exceptions import ReadTimeout, ConnectionError
import errno

# Добавляем текущую директорию в путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import BOT_TOKEN, WELCOME_MESSAGE, HELP_MESSAGE
from logger import setup_logger, log_user_action, log_error
from database import db

# Инициализация бота
bot = telebot.TeleBot(BOT_TOKEN)

# Настройка логирования
logger = setup_logger()

# Файл блокировки для предотвращения множественных запусков
LOCK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bot.lock')
lock_file = None


# Простейшее состояние диалога пользователей
user_flow_state = {}
user_add_book_drafts = {}


def acquire_lock():
    """
    Получить блокировку для предотвращения множественных запусков
    """
    global lock_file
    try:
        lock_file = open(LOCK_FILE, 'w')
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        lock_file.write(str(os.getpid()))
        lock_file.flush()
        logger.info("Lock acquired successfully")
        return True
    except (IOError, OSError) as e:
        logger.error(f"Failed to acquire lock: {e}")
        logger.error("Another instance of the bot is already running")
        return False


def release_lock():
    """
    Освободить блокировку
    """
    global lock_file
    try:
        if lock_file:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
            lock_file.close()
            lock_file = None
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
        logger.info("Lock released successfully")
    except Exception as e:
        logger.error(f"Failed to release lock: {e}")


def signal_handler(signum, frame):
    """
    Обработчик сигналов для корректного завершения работы
    """
    logger.info(f"Received signal {signum}, shutting down gracefully...")
    release_lock()
    sys.exit(0)


def setup_signal_handlers():
    """
    Настройка обработчиков сигналов
    """
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


@bot.message_handler(commands=['start'])
def handle_start(message):
    """
    Обработчик команды /start
    
    Args:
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
        from utils.keyboards import get_main_menu
        keyboard = get_main_menu()
        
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


@bot.message_handler(commands=['help'])
def handle_help(message):
    """
    Обработчик команды /help
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Requested help")
        
        bot.send_message(message.chat.id, HELP_MESSAGE)
        
    except Exception as e:
        log_error(e, "handle_help")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(commands=['cancel'])
def handle_cancel_command(message):
    """
    Отмена бронирования командой: /cancel <booking_id>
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

@bot.message_handler(commands=['admin'])
def handle_admin_command(message):
    """
    Обработчик команды /admin
    
    Args:
        message: Объект сообщения от Telegram
    """
    from handlers.admin import handle_admin_command as admin_handler
    admin_handler(bot, message)


@bot.message_handler(commands=['menu'])
def handle_menu_command(message):
    """
    Обработчик команды /menu для обновления главного меню
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Requested menu update")
        
        # Создаем главное меню
        from utils.keyboards import get_main_menu
        keyboard = get_main_menu()
        
        bot.send_message(
            message.chat.id,
            "🏠 Главное меню обновлено!\n\nВыберите действие:",
            reply_markup=keyboard
        )
        
    except Exception as e:
        log_error(e, "handle_menu_command")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


@bot.message_handler(commands=['profile'])
def handle_profile(message):
    """
    Обработчик команды /profile
    
    Args:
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
        user_bookings = db.get_user_bookings(user['id'])
        
        profile_text = f"""
👤 Ваш профиль:

🆔 ID: {user_id}
👤 Имя: {user['first_name'] or 'Не указано'}
📧 Username: @{user['username'] or 'Не указан'}
📅 Регистрация: {user['created_at'][:10]}

📚 Книг в каталоге: {len(user_books)}
📋 Активных бронирований: {len([b for b in user_bookings if b['status'] == 'pending'])}
📖 Арендованных книг: {len([b for b in user_bookings if b['status'] == 'active'])}
        """
        
        bot.send_message(message.chat.id, profile_text)
        
    except Exception as e:
        log_error(e, "handle_profile")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(func=lambda message: message.text == "📚 Мои книги")
def handle_my_books(message):
    """
    Обработчик кнопки "Мои книги"
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Viewed my books")
        
        # Получаем данные пользователя из БД
        user = db.get_user_by_telegram_id(user_id)
        if not user:
            bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
            return
        
        # Получаем книги пользователя
        user_books = db.get_books_by_owner(user['id'])
        
        if not user_books:
            bot.send_message(
                message.chat.id,
                "📚 Ваши книги:\n\nПока что у вас нет добавленных книг.\n\nИспользуйте кнопку '➕ Добавить книгу' для добавления."
            )
        else:
            books_text = "📚 Ваши книги:\n\n"
            for i, book in enumerate(user_books, 1):
                status = "✅ Доступна" if book['is_available'] else "❌ В аренде"
                books_text += f"{i}. **{book['title']}**\n"
                books_text += f"   Автор: {book['author']}\n"
                books_text += f"   Статус: {status}\n"
                if book['genre']:
                    books_text += f"   Жанр: {book['genre']}\n"
                books_text += "\n"
            
            bot.send_message(message.chat.id, books_text, parse_mode='Markdown')
        
    except Exception as e:
        log_error(e, "handle_my_books")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(func=lambda message: message.text == "🔍 Поиск книг")
def handle_search_books(message):
    """
    Обработчик кнопки "Поиск книг"
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Started book search")
        
        bot.send_message(
            message.chat.id,
            "🔍 Поиск книг:\n\nВведите название книги или автора для поиска:"
        )
        user_flow_state[message.from_user.id] = {
            'flow': 'search_books_wait_query'
        }
        
    except Exception as e:
        log_error(e, "handle_search_books")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(func=lambda message: message.text == "➕ Добавить книгу")
def handle_add_book(message):
    """
    Обработчик кнопки "Добавить книгу"
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Started adding book")
        
        bot.send_message(
            message.chat.id,
            "➕ Добавление книги:\n\nВведите название книги:"
        )
        user_flow_state[message.from_user.id] = {
            'flow': 'add_book_wait_title'
        }
        user_add_book_drafts[message.from_user.id] = {}
        
    except Exception as e:
        log_error(e, "handle_add_book")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(func=lambda message: message.text == "📋 Мои бронирования")
def handle_my_bookings(message):
    """
    Обработчик кнопки "Мои бронирования"
    
    Args:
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
        bookings = db.get_user_bookings(user['id'])
        if not bookings:
            bot.send_message(message.chat.id, "📋 Ваши бронирования:\n\nУ вас пока нет активных бронирований.")
            return
        for i, b in enumerate(bookings, 1):
            status = b.get('status', 'pending')
            title = b.get('title', 'Без названия')
            author = b.get('author', 'Без автора')
            date = (b.get('booking_date') or '')[:16]
            text = f"{i}. {title} — {author}\nСтатус: {status}\nДата: {date}"
            if status == 'pending':
                kb = types.InlineKeyboardMarkup()
                kb.add(
                    types.InlineKeyboardButton(
                        text="Отменить",
                        callback_data=f"cancel_booking_{b['id']}"
                    )
                )
                bot.send_message(message.chat.id, text, reply_markup=kb)
            else:
                bot.send_message(message.chat.id, text)
        
    except Exception as e:
        log_error(e, "handle_my_bookings")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


@bot.message_handler(func=lambda message: message.text == "ℹ️ Помощь")
def handle_help_button(message):
    """
    Обработчик кнопки "Помощь"
    
    Args:
        message: Объект сообщения от Telegram
    """
    handle_help(message)


@bot.message_handler(func=lambda message: message.text == "👤 Профиль")
def handle_profile_button(message):
    """
    Обработчик кнопки "Профиль"
    
    Args:
        message: Объект сообщения от Telegram
    """
    handle_profile(message)


@bot.message_handler(func=lambda message: message.text == "📖 Доступные книги")
def handle_available_books_button(message):
    """
    Обработчик кнопки "Доступные книги" для обычных пользователей
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Clicked Available Books button")
        
        from handlers.books import handle_available_books
        handle_available_books(bot, message)
    except Exception as e:
        log_error(e, "handle_available_books_button")
        bot.send_message(message.chat.id, "❌ Произошла ошибка при загрузке доступных книг.")


@bot.message_handler(func=lambda message: message.text == "🏠 Главное меню")
def handle_main_menu_button(message):
    """
    Обработчик кнопки "Главное меню"
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Returned to main menu")
        
        # Создаем главное меню
        from utils.keyboards import get_main_menu
        keyboard = get_main_menu()
        
        bot.send_message(
            message.chat.id,
            "🏠 Главное меню\n\nВыберите действие:",
            reply_markup=keyboard
        )
        
    except Exception as e:
        log_error(e, "handle_main_menu_button")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")


@bot.callback_query_handler(func=lambda call: call.data.startswith("book_info_"))
def on_book_info(call: types.CallbackQuery):
    try:
        book_id_str = call.data.split("book_info_")[-1]
        book_id = int(book_id_str)
        book = db.get_book_by_id(book_id)
        if not book:
            bot.answer_callback_query(call.id, "Книга не найдена")
            return
        status = "✅ Доступна" if book.get('is_available') else "❌ Недоступна"
        text = (
            f"📖 {book['title']}\n"
            f"👤 {book['author']}\n"
            f"🏷️ {book.get('genre') or '—'}\n"
            f"📅 Год: {book.get('year') or '—'}\n"
            f"Статус: {status}"
        )
        kb = types.InlineKeyboardMarkup()
        if book.get('is_available'):
            kb.add(types.InlineKeyboardButton("Забронировать", callback_data=f"book_book_{book_id}"))
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=text, reply_markup=kb)
    except Exception as e:
        log_error(e, "on_book_info")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("book_book_"))
def on_book_reserve(call: types.CallbackQuery):
    try:
        user_telegram_id = call.from_user.id
        user = db.get_user_by_telegram_id(user_telegram_id)
        if not user:
            bot.answer_callback_query(call.id, "Сначала используйте /start")
            return
        book_id = int(call.data.split("book_book_")[-1])
        book = db.get_book_by_id(book_id)
        if not book:
            bot.answer_callback_query(call.id, "Книга не найдена")
            return
        # Нельзя бронировать свою книгу
        if book.get('owner_id') == user['id']:
            bot.answer_callback_query(call.id, "Нельзя бронировать свою книгу")
            return
        # Проверим доступность
        if not book.get('is_available'):
            bot.answer_callback_query(call.id, "Книга уже недоступна")
            return
        # Создаем бронирование
        booking_id = db.create_booking(book_id=book_id, user_id=user['id'])
        bot.answer_callback_query(call.id, "Забронировано!")
        bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
        bot.send_message(call.message.chat.id, f"✅ Книга '{book['title']}' забронирована. Номер брони: {booking_id}")
    except Exception as e:
        log_error(e, "on_book_reserve")
        bot.answer_callback_query(call.id, "Ошибка бронирования")


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_booking_"))
def on_cancel_booking(call: types.CallbackQuery):
    try:
        user_telegram_id = call.from_user.id
        user = db.get_user_by_telegram_id(user_telegram_id)
        if not user:
            bot.answer_callback_query(call.id, "Сначала используйте /start")
            return
        booking_id = int(call.data.split("cancel_booking_")[-1])
        booking = db.get_booking_by_id(booking_id)
        if not booking:
            bot.answer_callback_query(call.id, "Бронь не найдена")
            return
        if booking['user_id'] != user['id']:
            bot.answer_callback_query(call.id, "Это не ваша бронь")
            return
        if booking.get('status') == 'cancelled':
            bot.answer_callback_query(call.id, "Бронь уже отменена")
            return
        success = db.cancel_booking(booking_id)
        if success:
            bot.answer_callback_query(call.id, "Отменено")
            bot.edit_message_reply_markup(chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=None)
            bot.send_message(call.message.chat.id, f"❎ Бронирование '{booking.get('title','книга')}' отменено")
        else:
            bot.answer_callback_query(call.id, "Не удалось отменить")
    except Exception as e:
        log_error(e, "on_cancel_booking")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("detail:"))
def on_book_info_legacy(call: types.CallbackQuery):
    try:
        book_id = int(call.data.split(":", 1)[1])
        call.data = f"book_info_{book_id}"
        on_book_info(call)
    except Exception as e:
        log_error(e, "on_book_info_legacy")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("reserve:"))
def on_book_reserve_legacy(call: types.CallbackQuery):
    try:
        book_id = int(call.data.split(":", 1)[1])
        call.data = f"book_book_{book_id}"
        on_book_reserve(call)
    except Exception as e:
        log_error(e, "on_book_reserve_legacy")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel:"))
def on_cancel_booking_legacy(call: types.CallbackQuery):
    try:
        booking_id = int(call.data.split(":", 1)[1])
        call.data = f"cancel_booking_{booking_id}"
        on_cancel_booking(call)
    except Exception as e:
        log_error(e, "on_cancel_booking_legacy")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("available_books_page_"))
def on_available_books_page(call: types.CallbackQuery):
    """
    Обработчик пагинации для списка доступных книг для обычных пользователей
    """
    try:
        user_id = call.from_user.id
        
        # Извлекаем номер страницы
        page_str = call.data.split("available_books_page_")[-1]
        page = int(page_str)
        
        # Создаем сообщение для обработчика
        class MockMessage:
            def __init__(self, chat_id, from_user):
                self.chat = type('Chat', (), {'id': chat_id})()
                self.from_user = from_user
        
        mock_message = MockMessage(call.message.chat.id, call.from_user)
        
        # Вызываем обработчик
        from handlers.books import handle_available_books
        handle_available_books(bot, mock_message, page)
        
        # Удаляем предыдущее сообщение
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass  # Игнорируем ошибки удаления
        
        bot.answer_callback_query(call.id, f"Страница {page}")
        
    except Exception as e:
        log_error(e, "on_available_books_page")
        bot.answer_callback_query(call.id, "❌ Ошибка загрузки страницы")

@bot.message_handler(func=lambda message: True)
def handle_other_messages(message):
    """
    Обработчик всех остальных сообщений
    
    Args:
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Sent message", f"Text: {message.text[:50]}...")

        # Если пользователь находится в каком-либо диалоге, обрабатываем
        state = user_flow_state.get(user_id)
        if state and state.get('flow') == 'search_books_wait_query':
            query = message.text.strip()
            try:
                results = db.search_books(query, limit=10)
                if not results:
                    bot.send_message(message.chat.id, "🙈 Ничего не найдено. Попробуйте другой запрос.")
                else:
                    for book in results:
                        text = f"📖 {book['title']}\n👤 {book['author']}\n"
                        if book.get('genre'):
                            text += f"🏷️ {book['genre']}\n"
                        kb = types.InlineKeyboardMarkup()
                        kb.add(
                            types.InlineKeyboardButton(
                                text="Подробнее",
                                callback_data=f"book_info_{book['id']}"
                            ),
                            types.InlineKeyboardButton(
                                text="Забронировать",
                                callback_data=f"book_book_{book['id']}"
                            ),
                        )
                        bot.send_message(message.chat.id, text, reply_markup=kb)
            except Exception as e:
                log_error(e, "search_books_query")
                bot.send_message(message.chat.id, "❌ Ошибка при поиске. Попробуйте позже.")
            finally:
                user_flow_state.pop(user_id, None)
            return

        if state and state.get('flow') == 'add_book_wait_title':
            title = message.text.strip()
            if not title:
                bot.send_message(message.chat.id, "Введите непустое название книги:")
                return
            user_add_book_drafts[user_id]['title'] = title
            user_flow_state[user_id] = {'flow': 'add_book_wait_author'}
            bot.send_message(message.chat.id, "Отлично! Теперь введите автора книги:")
            return

        if state and state.get('flow') == 'add_book_wait_author':
            author = message.text.strip()
            if not author:
                bot.send_message(message.chat.id, "Введите непустое имя автора:")
                return
            draft = user_add_book_drafts.get(user_id, {})
            draft['author'] = author
            # Создаем запись в БД
            user = db.get_user_by_telegram_id(user_id)
            if not user:
                bot.send_message(message.chat.id, "❌ Пользователь не найден. Используйте /start для регистрации.")
                user_flow_state.pop(user_id, None)
                user_add_book_drafts.pop(user_id, None)
                return
            try:
                book_id = db.create_book(
                    owner_id=user['id'],
                    title=draft['title'],
                    author=draft['author']
                )
                bot.send_message(message.chat.id, f"✅ Книга добавлена! ID: {book_id}")
            except Exception as e:
                log_error(e, "add_book_create")
                bot.send_message(message.chat.id, "❌ Не удалось добавить книгу. Попробуйте позже.")
            finally:
                user_flow_state.pop(user_id, None)
                user_add_book_drafts.pop(user_id, None)
            return

        bot.send_message(
            message.chat.id,
            "🤔 Я не понимаю эту команду.\n\nИспользуйте кнопки меню или команду /help для получения помощи."
        )
        
    except Exception as e:
        log_error(e, "handle_other_messages")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def main():
    """
    Основная функция запуска бота
    """
    try:
        logger.info("Starting RentBook bot...")
        logger.info(f"Bot token: {BOT_TOKEN[:10]}...")
        
        # Настройка обработчиков сигналов
        setup_signal_handlers()
        
        # Попытка получить блокировку
        if not acquire_lock():
            logger.error("Cannot start bot: another instance is already running")
            print("❌ Ошибка: другой экземпляр бота уже запущен!")
            print("   Проверьте запущенные процессы и остановите дублирующие экземпляры.")
            sys.exit(1)
        
        # Проверяем подключение к Telegram API
        try:
            bot_info = bot.get_me()
            logger.info(f"Bot connected successfully: @{bot_info.username}")
        except Exception as e:
            logger.error(f"Failed to connect to Telegram API: {e}")
            release_lock()
            print("❌ Ошибка подключения к Telegram API!")
            print("   Проверьте правильность токена бота.")
            sys.exit(1)

        # Перед стартом polling снимаем возможный webhook, чтобы избежать конфликтов
        try:
            # Новые версии поддерживают drop_pending_updates
            bot.remove_webhook()
            logger.info("Webhook removed (if existed)")
        except Exception as e:
            logger.warning(f"Failed to remove webhook (ignored): {e}")

        # Запускаем устойчивый цикл polling с автоматическими перезапусками
        logger.info("Bot is running...")
        print("✅ Бот успешно запущен!")
        print("   Для остановки используйте Ctrl+C")

        retry_delay_seconds = 5
        while True:
            try:
                bot.polling(
                    none_stop=True,
                    interval=0.5,
                    timeout=25,
                    long_polling_timeout=25
                )
            except telebot.apihelper.ApiTelegramException as e:
                if getattr(e, 'error_code', None) == 409:
                    logger.error("Conflict 409: another bot instance is running")
                    print("❌ Конфликт: другой экземпляр бота уже запущен!")
                    print("   Остановите другие экземпляры и попробуйте снова.")
                    break
                logger.error(f"Telegram API exception: {e}")
                print(f"⚠️ Ошибка Telegram API: {e}. Повтор через {retry_delay_seconds}s...")
                time.sleep(retry_delay_seconds)
                continue
            except (ReadTimeout, ConnectionError) as e:
                logger.warning(f"Network issue during polling: {e}")
                print(f"⚠️ Сетевой таймаут/ошибка. Повтор через {retry_delay_seconds}s...")
                time.sleep(retry_delay_seconds)
                continue
            except (BrokenPipeError, OSError) as e:
                logger.warning(f"Broken pipe or OS error during polling: {e}")
                print(f"⚠️ Ошибка соединения. Повтор через {retry_delay_seconds}s...")
                time.sleep(retry_delay_seconds)
                continue
            except KeyboardInterrupt:
                logger.info("Bot stopped by user")
                print("\n🛑 Бот остановлен пользователем")
                break
            except Exception as e:
                logger.error(f"Unexpected error during polling loop: {e}")
                print(f"❌ Неожиданная ошибка: {e}. Повтор через {retry_delay_seconds}s...")
                time.sleep(retry_delay_seconds)
                continue
            # Если polling по каким-то причинам завершился без исключения, подождем и перезапустим
            logger.warning("Polling stopped without exception. Restarting...")
            time.sleep(retry_delay_seconds)
        
    except Exception as e:
        log_error(e, "main")
        logger.error("Failed to start bot")
        print(f"❌ Критическая ошибка при запуске бота: {e}")
    finally:
        # Освобождаем блокировку при завершении
        release_lock()
        logger.info("Bot shutdown complete")


if __name__ == "__main__":
    main()
