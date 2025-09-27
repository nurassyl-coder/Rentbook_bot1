"""
Система логирования для RentBook бота
"""
import logging
import os
from datetime import datetime
from config import LOG_LEVEL, LOG_FILE


def setup_logger():
    """
    Настройка системы логирования
    
    Returns:
        logging.Logger: Настроенный логгер
    """
    # Создаем директорию для логов если её нет
    log_dir = os.path.dirname(LOG_FILE)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Настраиваем логгер
    logger = logging.getLogger('rentbook_bot')
    logger.setLevel(getattr(logging, LOG_LEVEL.upper()))
    
    # Создаем форматтер
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Обработчик для файла
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)
    
    # Обработчик для консоли
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    
    # Добавляем обработчики к логгеру
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def log_user_action(user_id: int, action: str, details: str = ""):
    """
    Логирование действий пользователя
    
    Args:
        user_id (int): ID пользователя
        action (str): Действие пользователя
        details (str): Дополнительные детали
    """
    logger = logging.getLogger('rentbook_bot')
    message = f"User {user_id}: {action}"
    if details:
        message += f" - {details}"
    logger.info(message)


def log_error(error: Exception, context: str = ""):
    """
    Логирование ошибок
    
    Args:
        error (Exception): Ошибка
        context (str): Контекст ошибки
    """
    logger = logging.getLogger('rentbook_bot')
    message = f"Error: {str(error)}"
    if context:
        message += f" in {context}"
    logger.error(message, exc_info=True)


def log_database_operation(operation: str, table: str, user_id: int = None):
    """
    Логирование операций с базой данных
    
    Args:
        operation (str): Тип операции (CREATE, READ, UPDATE, DELETE)
        table (str): Название таблицы
        user_id (int): ID пользователя (опционально)
    """
    logger = logging.getLogger('rentbook_bot')
    message = f"DB {operation} on {table}"
    if user_id:
        message += f" by user {user_id}"
    logger.debug(message)

