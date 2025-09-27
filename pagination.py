"""
Система пагинации для RentBook бота
"""
import telebot
from telebot import types
from typing import List, Dict, Any, Callable
from logger import log_user_action, log_error


class PaginationManager:
    """
    Менеджер пагинации для отображения больших списков
    """
    
    def __init__(self, bot, items_per_page: int = 5):
        """
        Инициализация менеджера пагинации
        
        Args:
            bot: Экземпляр Telegram бота
            items_per_page (int): Количество элементов на странице
        """
        self.bot = bot
        self.items_per_page = items_per_page
        self.user_pages = {}  # Состояние пагинации для каждого пользователя
    
    def create_paginated_message(self, user_id: int, items: List[Dict], 
                                title: str, page: int = 0,
                                item_formatter: Callable = None,
                                keyboard_buttons: List[Dict] = None) -> str:
        """
        Создать сообщение с пагинацией
        
        Args:
            user_id (int): ID пользователя
            items (List[Dict]): Список элементов для отображения
            title (str): Заголовок сообщения
            page (int): Номер страницы (начиная с 0)
            item_formatter (Callable): Функция для форматирования элемента
            keyboard_buttons (List[Dict]): Дополнительные кнопки клавиатуры
            
        Returns:
            str: Отформатированное сообщение
        """
        try:
            if not items:
                return f"{title}\n\n📭 Список пуст."
            
            # Сохраняем состояние пагинации
            self.user_pages[user_id] = {
                'items': items,
                'current_page': page,
                'total_pages': (len(items) - 1) // self.items_per_page + 1
            }
            
            # Вычисляем индексы для текущей страницы
            start_idx = page * self.items_per_page
            end_idx = start_idx + self.items_per_page
            
            page_items = items[start_idx:end_idx]
            
            # Формируем сообщение
            message = f"{title}\n\n"
            
            for i, item in enumerate(page_items, start_idx + 1):
                if item_formatter:
                    message += f"{i}. {item_formatter(item)}\n\n"
                else:
                    message += f"{i}. {str(item)}\n\n"
            
            # Добавляем информацию о странице
            total_pages = self.user_pages[user_id]['total_pages']
            message += f"📄 Страница {page + 1} из {total_pages}"
            
            return message
            
        except Exception as e:
            log_error(e, "create_paginated_message")
            return f"{title}\n\n❌ Ошибка при создании списка."
    
    def get_pagination_keyboard(self, user_id: int, callback_prefix: str, 
                               additional_buttons: List[Dict] = None) -> types.InlineKeyboardMarkup:
        """
        Создать клавиатуру пагинации
        
        Args:
            user_id (int): ID пользователя
            callback_prefix (str): Префикс для callback_data
            additional_buttons (List[Dict]): Дополнительные кнопки
            
        Returns:
            types.InlineKeyboardMarkup: Клавиатура пагинации
        """
        try:
            if user_id not in self.user_pages:
                return types.InlineKeyboardMarkup()
            
            page_info = self.user_pages[user_id]
            current_page = page_info['current_page']
            total_pages = page_info['total_pages']
            
            keyboard = types.InlineKeyboardMarkup()
            
            # Кнопки навигации
            row = []
            
            if current_page > 0:
                row.append(
                    types.InlineKeyboardButton(
                        text="⬅️",
                        callback_data=f"{callback_prefix}_page_{current_page - 1}"
                    )
                )
            
            row.append(
                types.InlineKeyboardButton(
                    text=f"{current_page + 1}/{total_pages}",
                    callback_data="page_info"
                )
            )
            
            if current_page < total_pages - 1:
                row.append(
                    types.InlineKeyboardButton(
                        text="➡️",
                        callback_data=f"{callback_prefix}_page_{current_page + 1}"
                    )
                )
            
            if row:
                keyboard.add(*row)
            
            # Дополнительные кнопки
            if additional_buttons:
                for button in additional_buttons:
                    keyboard.add(
                        types.InlineKeyboardButton(
                            text=button['text'],
                            callback_data=button['callback_data']
                        )
                    )
            
            return keyboard
            
        except Exception as e:
            log_error(e, "get_pagination_keyboard")
            return types.InlineKeyboardMarkup()
    
    def handle_page_change(self, call: types.CallbackQuery, callback_prefix: str,
                          message_updater: Callable, item_formatter: Callable = None,
                          additional_buttons: List[Dict] = None) -> bool:
        """
        Обработать смену страницы
        
        Args:
            call: Callback query
            callback_prefix (str): Префикс для callback_data
            message_updater (Callable): Функция для обновления сообщения
            item_formatter (Callable): Функция для форматирования элемента
            additional_buttons (List[Dict]): Дополнительные кнопки
            
        Returns:
            bool: True если обработка прошла успешно
        """
        try:
            user_id = call.from_user.id
            
            if user_id not in self.user_pages:
                self.bot.answer_callback_query(call.id, "❌ Сессия истекла")
                return False
            
            # Извлекаем номер страницы из callback_data
            callback_data = call.data
            if not callback_data.startswith(f"{callback_prefix}_page_"):
                return False
            
            page = int(callback_data.split("_page_")[1])
            
            # Обновляем сообщение
            page_info = self.user_pages[user_id]
            items = page_info['items']
            total_pages = page_info['total_pages']
            
            if page < 0 or page >= total_pages:
                self.bot.answer_callback_query(call.id, "❌ Неверная страница")
                return False
            
            # Создаем новое сообщение
            start_idx = page * self.items_per_page
            end_idx = start_idx + self.items_per_page
            page_items = items[start_idx:end_idx]
            
            message_text = message_updater(page_items, page)
            
            # Создаем новую клавиатуру
            keyboard = self.get_pagination_keyboard(user_id, callback_prefix, additional_buttons)
            
            # Обновляем сообщение
            self.bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=message_text,
                reply_markup=keyboard
            )
            
            # Обновляем состояние
            self.user_pages[user_id]['current_page'] = page
            
            self.bot.answer_callback_query(call.id)
            return True
            
        except Exception as e:
            log_error(e, "handle_page_change")
            self.bot.answer_callback_query(call.id, "❌ Ошибка при смене страницы")
            return False
    
    def clear_user_pagination(self, user_id: int) -> None:
        """
        Очистить состояние пагинации для пользователя
        
        Args:
            user_id (int): ID пользователя
        """
        if user_id in self.user_pages:
            del self.user_pages[user_id]
    
    def get_user_page_info(self, user_id: int) -> Dict:
        """
        Получить информацию о текущей странице пользователя
        
        Args:
            user_id (int): ID пользователя
            
        Returns:
            Dict: Информация о странице или пустой словарь
        """
        return self.user_pages.get(user_id, {})


# Глобальный экземпляр менеджера пагинации
pagination_manager = PaginationManager(None)  # Будет инициализирован в bot.py


def format_book_item(book: Dict) -> str:
    """
    Форматирование элемента книги для пагинации
    
    Args:
        book (Dict): Данные книги
        
    Returns:
        str: Отформатированная строка
    """
    status = "✅ Доступна" if book.get('is_available') else "❌ В аренде"
    
    text = f"📖 **{book['title']}**\n"
    text += f"👤 {book['author']}\n"
    text += f"🏷️ {book.get('genre', 'Не указан')}\n"
    text += f"📊 {status}"
    
    return text


def format_booking_item(booking: Dict) -> str:
    """
    Форматирование элемента бронирования для пагинации
    
    Args:
        booking (Dict): Данные бронирования
        
    Returns:
        str: Отформатированная строка
    """
    status_emoji = {
        'pending': '⏳',
        'active': '🟢',
        'completed': '✅',
        'cancelled': '❌'
    }.get(booking.get('status', 'unknown'), '❓')
    
    text = f"{status_emoji} **{booking['title']}**\n"
    text += f"👤 {booking['author']}\n"
    text += f"📅 {booking.get('booking_date', '')[:16]}"
    
    return text


def format_user_item(user: Dict) -> str:
    """
    Форматирование элемента пользователя для пагинации
    
    Args:
        user (Dict): Данные пользователя
        
    Returns:
        str: Отформатированная строка
    """
    text = f"👤 **{user.get('first_name', 'Не указано')}**\n"
    text += f"📧 @{user.get('username', 'Не указан')}\n"
    text += f"📚 Книг: {user.get('books_count', 0)}\n"
    text += f"📅 Регистрация: {user.get('created_at', '')[:10]}"
    
    return text
