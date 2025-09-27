"""
Обработчики для работы с книгами
"""
import telebot
from telebot import types
from logger import log_user_action, log_error
from database import db


def handle_my_books(bot, message):
    """
    Обработчик кнопки "Мои книги"
    
    Args:
        bot: Экземпляр бота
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


def handle_add_book(bot, message, user_flow_state, user_add_book_drafts):
    """
    Обработчик кнопки "Добавить книгу"
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
        user_add_book_drafts: Словарь черновиков добавления книг
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Started adding book")
        
        bot.send_message(
            message.chat.id,
            "➕ Добавление книги:\n\nВведите название книги:"
        )
        user_flow_state[user_id] = {
            'flow': 'add_book_wait_title'
        }
        user_add_book_drafts[user_id] = {}
        
    except Exception as e:
        log_error(e, "handle_add_book")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def handle_add_book_title(bot, message, user_flow_state, user_add_book_drafts):
    """
    Обработчик ввода названия книги
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
        user_add_book_drafts: Словарь черновиков добавления книг
    """
    title = message.text.strip()
    user_id = message.from_user.id
    
    if not title:
        bot.send_message(message.chat.id, "Введите непустое название книги:")
        return
    
    user_add_book_drafts[user_id]['title'] = title
    user_flow_state[user_id] = {'flow': 'add_book_wait_author'}
    bot.send_message(message.chat.id, "Отлично! Теперь введите автора книги:")


def handle_add_book_author(bot, message, user_flow_state, user_add_book_drafts):
    """
    Обработчик ввода автора книги
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
        user_add_book_drafts: Словарь черновиков добавления книг
    """
    author = message.text.strip()
    user_id = message.from_user.id
    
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


def handle_available_books(bot, message, page=1):
    """
    Показать список доступных книг для обычных пользователей
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        page: Номер страницы (по умолчанию 1)
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Viewed available books")
        
        # Параметры пагинации
        books_per_page = 5  # Меньше книг для обычных пользователей
        offset = (page - 1) * books_per_page
        
        # Получаем доступные книги
        available_books = db.get_available_books(limit=books_per_page, offset=offset)
        total_count = db.get_available_books_count()
        total_pages = (total_count + books_per_page - 1) // books_per_page
        
        if not available_books:
            bot.send_message(message.chat.id, "📚 Доступные книги:\n\nК сожалению, сейчас нет доступных книг для аренды.")
            return
        
        books_text = f"📚 Доступные книги (страница {page}/{total_pages}):\n\n"
        books_text += f"Всего доступно: {total_count} книг\n\n"
        
        for i, book in enumerate(available_books, 1):
            books_text += f"{offset + i}. **{book['title']}**\n"
            books_text += f"   👤 Автор: {book['author']}\n"
            if book['genre']:
                books_text += f"   🏷️ Жанр: {book['genre']}\n"
            if book['year']:
                books_text += f"   📅 Год: {book['year']}\n"
            books_text += "\n"
        
        # Создаем клавиатуру пагинации
        keyboard = types.InlineKeyboardMarkup()
        
        # Кнопки навигации
        nav_buttons = []
        if page > 1:
            nav_buttons.append(
                types.InlineKeyboardButton(
                    text="⬅️ Предыдущая",
                    callback_data=f"available_books_page_{page - 1}"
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
                    callback_data=f"available_books_page_{page + 1}"
                )
            )
        
        if nav_buttons:
            keyboard.add(*nav_buttons)
        
        # Кнопка обновления
        keyboard.add(
            types.InlineKeyboardButton(
                text="🔄 Обновить",
                callback_data="available_books_page_1"
            )
        )
        
        bot.send_message(message.chat.id, books_text, reply_markup=keyboard, parse_mode='Markdown')
        
    except Exception as e:
        log_error(e, "handle_available_books")
        bot.send_message(message.chat.id, "❌ Произошла ошибка. Попробуйте позже.")
