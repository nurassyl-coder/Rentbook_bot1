"""
Обработчик команды /help и кнопки помощи
"""
import telebot
from logger import log_user_action, log_error


def handle_help(bot, message):
    """
    Обработчик команды /help
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    try:
        user_id = message.from_user.id
        log_user_action(user_id, "Requested help")
        
        from config import HELP_MESSAGE
        bot.send_message(message.chat.id, HELP_MESSAGE)
        
    except Exception as e:
        log_error(e, "handle_help")
        bot.send_message(
            message.chat.id,
            "❌ Произошла ошибка. Попробуйте позже."
        )


def handle_help_button(bot, message):
    """
    Обработчик кнопки "Помощь"
    
    Args:
        bot: Экземпляр бота
        message: Объект сообщения от Telegram
    """
    handle_help(bot, message)