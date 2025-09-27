"""
Клавиатуры и меню для RentBook бота
"""
import telebot
from telebot import types


def get_main_menu():
    """
    Создает главное меню бота
    
    Returns:
        types.ReplyKeyboardMarkup: Главное меню
    """
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(
        types.KeyboardButton("📚 Мои книги"),
        types.KeyboardButton("🔍 Поиск книг")
    )
    keyboard.add(
        types.KeyboardButton("📖 Доступные книги"),
        types.KeyboardButton("➕ Добавить книгу")
    )
    keyboard.add(
        types.KeyboardButton("📋 Мои бронирования"),
        types.KeyboardButton("ℹ️ Помощь")
    )
    keyboard.add(
        types.KeyboardButton("👤 Профиль")
    )
    return keyboard


def get_book_info_keyboard(book_id, is_available=True, can_reserve=True):
    """
    Создает клавиатуру для информации о книге
    
    Args:
        book_id (int): ID книги
        is_available (bool): Доступна ли книга
        can_reserve (bool): Можно ли забронировать
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура для книги
    """
    keyboard = types.InlineKeyboardMarkup()
    
    if is_available and can_reserve:
        keyboard.add(
            types.InlineKeyboardButton(
                text="📖 Подробнее",
                callback_data=f"book_info_{book_id}"
            ),
            types.InlineKeyboardButton(
                text="📝 Забронировать",
                callback_data=f"book_book_{book_id}"
            )
        )
    else:
        keyboard.add(
            types.InlineKeyboardButton(
                text="📖 Подробнее",
                callback_data=f"book_info_{book_id}"
            )
        )
    
    return keyboard


def get_search_results_keyboard(book_id, is_available=True):
    """
    Создает клавиатуру для результатов поиска
    
    Args:
        book_id (int): ID книги
        is_available (bool): Доступна ли книга
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура для результатов поиска
    """
    keyboard = types.InlineKeyboardMarkup()
    
    if is_available:
        keyboard.add(
            types.InlineKeyboardButton(
                text="📖 Подробнее",
                callback_data=f"book_info_{book_id}"
            ),
            types.InlineKeyboardButton(
                text="📝 Забронировать",
                callback_data=f"book_book_{book_id}"
            )
        )
    else:
        keyboard.add(
            types.InlineKeyboardButton(
                text="📖 Подробнее",
                callback_data=f"book_info_{book_id}"
            )
        )
    
    return keyboard


def get_booking_management_keyboard(booking_id):
    """
    Создает клавиатуру для управления бронированием
    
    Args:
        booking_id (int): ID бронирования
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура управления бронированием
    """
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton(
            text="❌ Отменить бронирование",
            callback_data=f"cancel_booking_{booking_id}"
        )
    )
    return keyboard


def get_back_to_menu_keyboard():
    """
    Создает клавиатуру "Назад в меню"
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура "Назад в меню"
    """
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton(
            text="🏠 Главное меню",
            callback_data="main_menu"
        )
    )
    return keyboard


def get_confirmation_keyboard(action, data):
    """
    Создает клавиатуру подтверждения действия
    
    Args:
        action (str): Действие для подтверждения
        data (str): Данные для действия
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура подтверждения
    """
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton(
            text="✅ Да",
            callback_data=f"confirm_{action}_{data}"
        ),
        types.InlineKeyboardButton(
            text="❌ Нет",
            callback_data=f"cancel_{action}_{data}"
        )
    )
    return keyboard


def get_admin_menu():
    """
    Создает меню администратора
    
    Returns:
        types.ReplyKeyboardMarkup: Меню администратора
    """
    keyboard = types.ReplyKeyboardMarkup(resize_keyboard=True)
    keyboard.add(
        types.KeyboardButton("📊 Статистика"),
        types.KeyboardButton("👥 Пользователи")
    )
    keyboard.add(
        types.KeyboardButton("📚 Модерация книг"),
        types.KeyboardButton("📖 Доступные книги")
    )
    keyboard.add(
        types.KeyboardButton("🔧 Настройки"),
        types.KeyboardButton("📢 Рассылка")
    )
    keyboard.add(
        types.KeyboardButton("🏠 Главное меню")
    )
    return keyboard


def get_pagination_keyboard(current_page, total_pages, prefix):
    """
    Создает клавиатуру пагинации
    
    Args:
        current_page (int): Текущая страница
        total_pages (int): Общее количество страниц
        prefix (str): Префикс для callback_data
    
    Returns:
        types.InlineKeyboardMarkup: Клавиатура пагинации
    """
    keyboard = types.InlineKeyboardMarkup()
    row = []
    
    # Кнопка "Предыдущая"
    if current_page > 1:
        row.append(
            types.InlineKeyboardButton(
                text="⬅️",
                callback_data=f"{prefix}_page_{current_page - 1}"
            )
        )
    
    # Информация о странице
    row.append(
        types.InlineKeyboardButton(
            text=f"{current_page}/{total_pages}",
            callback_data="page_info"
        )
    )
    
    # Кнопка "Следующая"
    if current_page < total_pages:
        row.append(
            types.InlineKeyboardButton(
                text="➡️",
                callback_data=f"{prefix}_page_{current_page + 1}"
            )
        )
    
    if row:
        keyboard.add(*row)
    
    return keyboard