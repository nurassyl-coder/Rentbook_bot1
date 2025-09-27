"""
Основной файл RentBook Telegram бота (обновленная версия)
"""
import telebot
from telebot import types
import sys
import os
import fcntl
import signal
import time
from requests.exceptions import ReadTimeout, ConnectionError

# Добавляем текущую директорию в путь для импорта модулей
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import BOT_TOKEN, WELCOME_MESSAGE, HELP_MESSAGE
from logger import setup_logger, log_user_action, log_error
from database import db

# Импорты handlers
from handlers.start import handle_start
from handlers.help import handle_help, handle_help_button
from handlers.profile import handle_profile, handle_profile_button
from handlers.books import handle_my_books, handle_add_book, handle_add_book_title, handle_add_book_author
from handlers.search import handle_search_books, handle_search_query
from handlers.bookings import handle_my_bookings, handle_cancel_command
from handlers.rentals import handle_my_rentals
from handlers.admin import handle_admin_command, is_admin

# Импорты utils
from utils.keyboards import get_main_menu, get_book_info_keyboard, get_search_results_keyboard
from utils.notifications import NotificationManager
from utils.pagination import PaginationManager
from utils.cache import cache

# Инициализация бота
bot = telebot.TeleBot(BOT_TOKEN)

# Настройка логирования
logger = setup_logger()

# Инициализация менеджеров
notification_manager = NotificationManager(bot)
pagination_manager = PaginationManager(bot)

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
def handle_start_command(message):
    """
    Обработчик команды /start
    """
    handle_start(bot, message)


@bot.message_handler(commands=['help'])
def handle_help_command(message):
    """
    Обработчик команды /help
    """
    handle_help(bot, message)


@bot.message_handler(commands=['profile'])
def handle_profile_command(message):
    """
    Обработчик команды /profile
    """
    handle_profile(bot, message)


@bot.message_handler(commands=['cancel'])
def handle_cancel_command_wrapper(message):
    """
    Обработчик команды /cancel
    """
    handle_cancel_command(bot, message)


@bot.message_handler(commands=['admin'])
def handle_admin_command_wrapper(message):
    """
    Обработчик команды /admin
    """
    handle_admin_command(bot, message)


@bot.message_handler(commands=['rentals'])
def handle_rentals_command(message):
    """
    Обработчик команды /rentals
    """
    handle_my_rentals(bot, message)


@bot.message_handler(func=lambda message: message.text == "📚 Мои книги")
def handle_my_books_wrapper(message):
    """
    Обработчик кнопки "Мои книги"
    """
    handle_my_books(bot, message)


@bot.message_handler(func=lambda message: message.text == "🔍 Поиск книг")
def handle_search_books_wrapper(message):
    """
    Обработчик кнопки "Поиск книг"
    """
    handle_search_books(bot, message, user_flow_state)


@bot.message_handler(func=lambda message: message.text == "➕ Добавить книгу")
def handle_add_book_wrapper(message):
    """
    Обработчик кнопки "Добавить книгу"
    """
    handle_add_book(bot, message, user_flow_state, user_add_book_drafts)


@bot.message_handler(func=lambda message: message.text == "📋 Мои бронирования")
def handle_my_bookings_wrapper(message):
    """
    Обработчик кнопки "Мои бронирования"
    """
    handle_my_bookings(bot, message)


@bot.message_handler(func=lambda message: message.text == "ℹ️ Помощь")
def handle_help_button_wrapper(message):
    """
    Обработчик кнопки "Помощь"
    """
    handle_help_button(bot, message)


@bot.message_handler(func=lambda message: message.text == "👤 Профиль")
def handle_profile_button_wrapper(message):
    """
    Обработчик кнопки "Профиль"
    """
    handle_profile_button(bot, message)


@bot.callback_query_handler(func=lambda call: call.data.startswith("book_info_"))
def on_book_info(call: types.CallbackQuery):
    """
    Обработчик callback для просмотра информации о книге
    """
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
        
        keyboard = get_book_info_keyboard(book_id, book.get('is_available', False))
        bot.edit_message_text(
            chat_id=call.message.chat.id, 
            message_id=call.message.message_id, 
            text=text, 
            reply_markup=keyboard
        )
    except Exception as e:
        log_error(e, "on_book_info")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.callback_query_handler(func=lambda call: call.data.startswith("book_book_"))
def on_book_reserve(call: types.CallbackQuery):
    """
    Обработчик callback для бронирования книги
    """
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
        
        # Уведомляем владельца
        try:
            notification_manager.notify_new_booking(
                book['owner_id'],
                book['title'],
                user.get('first_name', 'Не указано')
            )
        except Exception as e:
            log_error(e, "notify_new_booking")
        
        bot.answer_callback_query(call.id, "Забронировано!")
        bot.edit_message_reply_markup(
            chat_id=call.message.chat.id, 
            message_id=call.message.message_id, 
            reply_markup=None
        )
        bot.send_message(
            call.message.chat.id, 
            f"✅ Книга '{book['title']}' забронирована. Номер брони: {booking_id}"
        )
    except Exception as e:
        log_error(e, "on_book_reserve")
        bot.answer_callback_query(call.id, "Ошибка бронирования")


@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_booking_"))
def on_cancel_booking(call: types.CallbackQuery):
    """
    Обработчик callback для отмены бронирования
    """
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
            # Уведомляем владельца об отмене
            try:
                book = db.get_book_by_id(booking['book_id'])
                if book:
                    notification_manager.notify_booking_cancelled(
                        book['owner_id'],
                        book['title'],
                        user.get('first_name', 'Не указано')
                    )
            except Exception as e:
                log_error(e, "notify_booking_cancelled")
            
            bot.answer_callback_query(call.id, "Отменено")
            bot.edit_message_reply_markup(
                chat_id=call.message.chat.id, 
                message_id=call.message.message_id, 
                reply_markup=None
            )
            bot.send_message(
                call.message.chat.id, 
                f"❎ Бронирование '{booking.get('title','книга')}' отменено"
            )
        else:
            bot.answer_callback_query(call.id, "Не удалось отменить")
    except Exception as e:
        log_error(e, "on_cancel_booking")
        bot.answer_callback_query(call.id, "Ошибка")


@bot.message_handler(func=lambda message: True)
def handle_other_messages(message):
    """
    Обработчик всех остальных сообщений
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Sent message", f"Text: {message.text[:50]}...")

        # Если пользователь находится в каком-либо диалоге, обрабатываем
        state = user_flow_state.get(user_id)
        if state and state.get('flow') == 'search_books_wait_query':
            handle_search_query(bot, message, user_flow_state)
            return

        if state and state.get('flow') == 'add_book_wait_title':
            handle_add_book_title(bot, message, user_flow_state, user_add_book_drafts)
            return

        if state and state.get('flow') == 'add_book_wait_author':
            handle_add_book_author(bot, message, user_flow_state, user_add_book_drafts)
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


def cleanup_tasks():
    """
    Выполнение задач очистки
    """
    try:
        # Очистка истекших записей кэша
        expired_count = cache.cleanup_expired()
        if expired_count > 0:
            logger.info(f"Cleaned up {expired_count} expired cache entries")
        
        # Проверка просроченных аренд
        notification_manager.check_overdue_rentals()
        
        # Проверка напоминаний о возврате
        notification_manager.check_return_reminders()
        
    except Exception as e:
        log_error(e, "cleanup_tasks")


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

        # Перед стартом polling снимаем возможный webhook
        try:
            bot.remove_webhook()
            logger.info("Webhook removed (if existed)")
        except Exception as e:
            logger.warning(f"Failed to remove webhook (ignored): {e}")

        # Запускаем устойчивый цикл polling с автоматическими перезапусками
        logger.info("Bot is running...")
        print("✅ Бот успешно запущен!")
        print("   Для остановки используйте Ctrl+C")

        retry_delay_seconds = 5
        cleanup_counter = 0
        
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
            except KeyboardInterrupt:
                logger.info("Bot stopped by user")
                print("\n🛑 Бот остановлен пользователем")
                break
            except Exception as e:
                logger.error(f"Unexpected error during polling loop: {e}")
                print(f"❌ Неожиданная ошибка: {e}. Повтор через {retry_delay_seconds}s...")
                time.sleep(retry_delay_seconds)
                continue
            
            # Выполняем задачи очистки каждые 100 итераций
            cleanup_counter += 1
            if cleanup_counter >= 100:
                cleanup_tasks()
                cleanup_counter = 0
            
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
