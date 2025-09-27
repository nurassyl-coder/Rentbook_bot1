"""
Обработчики для поиска книг
"""
import telebot
from telebot import types
from logger import log_user_action, log_error
from database import db


def handle_search_books(bot, message, user_flow_state):
    """
    Обработчик кнопки "Поиск книг"
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Started book search")
        
        bot.send_message(
            message.chat.id,
            "🔍 Поиск книг:\n\nВведите название книги или автора для поиска:"
        )
        user_flow_state[user_id] = {
            'flow': 'search_books_wait_query'
        }
        
    except Exception as e:
        log_error(e, "handle_search_books")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def handle_search_query(bot, message, user_flow_state):
    """
    Обработчик поискового запроса
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
        user_flow_state: Словарь состояний пользователей
    """
    query = message.text.strip()
    user_id = message.from_user.id
    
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
