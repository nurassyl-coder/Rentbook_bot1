"""
Система уведомлений для RentBook бота
"""
import telebot
from datetime import datetime, timedelta
from logger import log_error, log_user_action
from database import db


class NotificationManager:
    """
    Менеджер уведомлений
    """
    
    def __init__(self, bot):
        """
        Инициализация менеджера уведомлений
        
        Args:
            bot: Экземпляр Telegram бота
        """
        self.bot = bot
    
    def send_notification(self, user_id: int, message: str, parse_mode: str = None):
        """
        Отправить уведомление пользователю
        
        Args:
            user_id (int): ID пользователя
            message (str): Текст сообщения
            parse_mode (str): Режим парсинга (Markdown, HTML)
        """
        try:
            self.bot.send_message(user_id, message, parse_mode=parse_mode)
            log_user_action(user_id, "Received notification")
        except Exception as e:
            log_error(e, f"send_notification to user {user_id}")
    
    def notify_new_booking(self, owner_id: int, book_title: str, renter_name: str):
        """
        Уведомить владельца о новом бронировании
        
        Args:
            owner_id (int): ID владельца книги
            book_title (str): Название книги
            renter_name (str): Имя арендатора
        """
        message = f"""
📚 Новое бронирование!

📖 Книга: {book_title}
👤 Забронировал: {renter_name}
📅 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}

Используйте кнопку "Мои книги" для управления бронированием.
        """
        
        self.send_notification(owner_id, message)
    
    def notify_booking_cancelled(self, owner_id: int, book_title: str, renter_name: str):
        """
        Уведомить владельца об отмене бронирования
        
        Args:
            owner_id (int): ID владельца книги
            book_title (str): Название книги
            renter_name (str): Имя арендатора
        """
        message = f"""
❌ Бронирование отменено

📖 Книга: {book_title}
👤 Отменил: {renter_name}
📅 Время: {datetime.now().strftime('%d.%m.%Y %H:%M')}

Книга снова доступна для бронирования.
        """
        
        self.send_notification(owner_id, message)
    
    def notify_rental_started(self, renter_id: int, book_title: str, owner_name: str, end_date: datetime):
        """
        Уведомить арендатора о начале аренды
        
        Args:
            renter_id (int): ID арендатора
            book_title (str): Название книги
            owner_name (str): Имя владельца
            end_date (datetime): Дата окончания аренды
        """
        message = f"""
🎉 Аренда начата!

📖 Книга: {book_title}
👤 Владелец: {owner_name}
📅 Возврат до: {end_date.strftime('%d.%m.%Y')}

Не забудьте вернуть книгу в срок! 📚
        """
        
        self.send_notification(renter_id, message)
    
    def notify_rental_ended(self, renter_id: int, book_title: str):
        """
        Уведомить арендатора о завершении аренды
        
        Args:
            renter_id (int): ID арендатора
            book_title (str): Название книги
        """
        message = f"""
📚 Аренда завершена!

📖 Книга: {book_title}
📅 Время возврата: {datetime.now().strftime('%d.%m.%Y %H:%M')}

Спасибо за использование RentBook! 📖✨
        """
        
        self.send_notification(renter_id, message)
    
    def notify_overdue_rental(self, renter_id: int, book_title: str, days_overdue: int):
        """
        Уведомить о просроченной аренде
        
        Args:
            renter_id (int): ID арендатора
            book_title (str): Название книги
            days_overdue (int): Количество дней просрочки
        """
        message = f"""
⚠️ Просрочка аренды!

📖 Книга: {book_title}
📅 Просрочено на: {days_overdue} дней

Пожалуйста, верните книгу как можно скорее.
        """
        
        self.send_notification(renter_id, message)
    
    def notify_return_reminder(self, renter_id: int, book_title: str, days_left: int):
        """
        Напомнить о возврате книги
        
        Args:
            renter_id (int): ID арендатора
            book_title (str): Название книги
            days_left (int): Количество дней до возврата
        """
        message = f"""
📅 Напоминание о возврате

📖 Книга: {book_title}
⏰ Осталось дней: {days_left}

Не забудьте вернуть книгу в срок!
        """
        
        self.send_notification(renter_id, message)
    
    def check_overdue_rentals(self):
        """
        Проверить просроченные аренды и отправить уведомления
        """
        try:
            # Получаем все активные аренды
            conn = db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT r.*, b.title, u.username, u.first_name
                FROM rentals r
                JOIN books b ON r.book_id = b.id
                JOIN users u ON r.renter_id = u.id
                WHERE r.status = 'active' AND r.end_date < ?
            """, (datetime.now(),))
            
            overdue_rentals = cursor.fetchall()
            conn.close()
            
            for rental in overdue_rentals:
                rental_dict = dict(rental)
                days_overdue = (datetime.now() - datetime.fromisoformat(rental_dict['end_date'])).days
                
                if days_overdue > 0:
                    self.notify_overdue_rental(
                        rental_dict['renter_id'],
                        rental_dict['title'],
                        days_overdue
                    )
            
            log_user_action(0, "Checked overdue rentals", f"Found {len(overdue_rentals)} overdue")
            
        except Exception as e:
            log_error(e, "check_overdue_rentals")
    
    def check_return_reminders(self):
        """
        Проверить аренды, которым скоро нужно вернуть книги
        """
        try:
            # Получаем аренды, которые заканчиваются в ближайшие 2 дня
            reminder_date = datetime.now() + timedelta(days=2)
            
            conn = db.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT r.*, b.title, u.username, u.first_name
                FROM rentals r
                JOIN books b ON r.book_id = b.id
                JOIN users u ON r.renter_id = u.id
                WHERE r.status = 'active' 
                AND r.end_date <= ? 
                AND r.end_date > ?
            """, (reminder_date, datetime.now()))
            
            reminder_rentals = cursor.fetchall()
            conn.close()
            
            for rental in reminder_rentals:
                rental_dict = dict(rental)
                end_date = datetime.fromisoformat(rental_dict['end_date'])
                days_left = (end_date - datetime.now()).days + 1
                
                self.notify_return_reminder(
                    rental_dict['renter_id'],
                    rental_dict['title'],
                    days_left
                )
            
            log_user_action(0, "Checked return reminders", f"Sent {len(reminder_rentals)} reminders")
            
        except Exception as e:
            log_error(e, "check_return_reminders")
    
    def send_daily_stats(self, admin_id: int):
        """
        Отправить ежедневную статистику администратору
        
        Args:
            admin_id (int): ID администратора
        """
        try:
            stats = db.get_system_statistics()
            
            message = f"""
📊 Ежедневная статистика RentBook

👥 Пользователей: {stats['total_users']}
📚 Всего книг: {stats['total_books']}
✅ Доступно книг: {stats['available_books']}
📋 Активных бронирований: {stats['active_bookings']}
📖 Активных аренд: {stats['active_rentals']}

📅 Дата: {datetime.now().strftime('%d.%m.%Y')}
            """
            
            self.send_notification(admin_id, message)
            
        except Exception as e:
            log_error(e, "send_daily_stats")
