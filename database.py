"""
Модуль для работы с базой данных RentBook
"""
import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from config import DATABASE_PATH
from logger import log_database_operation, log_error


class DatabaseManager:
    """
    Менеджер для работы с базой данных
    """
    
    def __init__(self, db_path: str = DATABASE_PATH):
        """
        Инициализация менеджера базы данных
        
        Args:
            db_path (str): Путь к файлу базы данных
        """
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self) -> sqlite3.Connection:
        """
        Получение соединения с базой данных
        
        Returns:
            sqlite3.Connection: Соединение с БД
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Для доступа к колонкам по имени
            return conn
        except Exception as e:
            log_error(e, "get_connection")
            raise
    
    def init_database(self):
        """
        Инициализация базы данных и создание таблиц
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Создание таблицы пользователей
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT,
                    first_name TEXT,
                    last_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_active BOOLEAN DEFAULT 1
                )
            """)
            
            # Создание таблицы книг
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS books (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    author TEXT NOT NULL,
                    genre TEXT,
                    year INTEGER,
                    description TEXT,
                    isbn TEXT,
                    language TEXT DEFAULT 'ru',
                    condition TEXT DEFAULT 'good',
                    is_available BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (owner_id) REFERENCES users (id)
                )
            """)
            
            # Создание таблицы бронирований
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    status TEXT DEFAULT 'pending',
                    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    rental_start_date TIMESTAMP,
                    rental_end_date TIMESTAMP,
                    notes TEXT,
                    FOREIGN KEY (book_id) REFERENCES books (id),
                    FOREIGN KEY (user_id) REFERENCES users (id)
                )
            """)
            
            # Создание таблицы аренды
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rentals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    book_id INTEGER NOT NULL,
                    renter_id INTEGER NOT NULL,
                    owner_id INTEGER NOT NULL,
                    start_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    end_date TIMESTAMP,
                    actual_return_date TIMESTAMP,
                    status TEXT DEFAULT 'active',
                    notes TEXT,
                    FOREIGN KEY (book_id) REFERENCES books (id),
                    FOREIGN KEY (renter_id) REFERENCES users (id),
                    FOREIGN KEY (owner_id) REFERENCES users (id)
                )
            """)
            
            # Создание индексов для оптимизации
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_telegram_id ON users(telegram_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_owner_id ON books(owner_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_title ON books(title)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_author ON books(author)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_books_available ON books(is_available)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_user_id ON bookings(user_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_book_id ON bookings(book_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rentals_renter_id ON rentals(renter_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_rentals_owner_id ON rentals(owner_id)")
            
            conn.commit()
            conn.close()
            
            log_database_operation("CREATE", "database_tables")
            
        except Exception as e:
            log_error(e, "init_database")
            raise
    
    # === CRUD операции для пользователей ===
    
    def create_user(self, telegram_id: int, username: str = None, 
                   first_name: str = None, last_name: str = None) -> int:
        """
        Создание нового пользователя
        
        Args:
            telegram_id (int): Telegram ID пользователя
            username (str): Username пользователя
            first_name (str): Имя пользователя
            last_name (str): Фамилия пользователя
            
        Returns:
            int: ID созданного пользователя
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            # Пытаемся вставить нового пользователя, если запись уже существует — игнорируем
            cursor.execute("""
                INSERT OR IGNORE INTO users (telegram_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            """, (telegram_id, username, first_name, last_name))

            if cursor.rowcount > 0:
                # Реально создана новая запись
                user_id = cursor.lastrowid
                conn.commit()
                conn.close()
                log_database_operation("CREATE", "users", telegram_id)
                return user_id

            # Запись существовала — достаём существующего пользователя
            cursor.execute("SELECT id FROM users WHERE telegram_id = ?", (telegram_id,))
            row = cursor.fetchone()
            conn.close()
            if row:
                log_database_operation("READ", "users", telegram_id)
                return row[0]

            # Непредвиденный случай — повторим вставку как обычную с исключением
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (telegram_id, username, first_name, last_name)
                VALUES (?, ?, ?, ?)
            """, (telegram_id, username, first_name, last_name))
            user_id = cursor.lastrowid
            conn.commit()
            conn.close()
            log_database_operation("CREATE", "users", telegram_id)
            return user_id

        except Exception as e:
            log_error(e, "create_user")
            raise
    
    def get_user_by_telegram_id(self, telegram_id: int) -> Optional[Dict]:
        """
        Получение пользователя по Telegram ID
        
        Args:
            telegram_id (int): Telegram ID пользователя
            
        Returns:
            Dict: Данные пользователя или None
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                log_database_operation("READ", "users", telegram_id)
                return dict(user)
            return None
            
        except Exception as e:
            log_error(e, "get_user_by_telegram_id")
            raise
    
    def update_user(self, telegram_id: int, **kwargs) -> bool:
        """
        Обновление данных пользователя
        
        Args:
            telegram_id (int): Telegram ID пользователя
            **kwargs: Поля для обновления
            
        Returns:
            bool: True если обновление прошло успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Формируем запрос обновления
            set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
            values = list(kwargs.values()) + [telegram_id]
            
            cursor.execute(f"""
                UPDATE users SET {set_clause}
                WHERE telegram_id = ?
            """, values)
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("UPDATE", "users", telegram_id)
            return success
            
        except Exception as e:
            log_error(e, "update_user")
            raise
    
    # === CRUD операции для книг ===
    
    def create_book(self, owner_id: int, title: str, author: str, 
                   genre: str = None, year: int = None, description: str = None,
                   isbn: str = None, language: str = 'ru', condition: str = 'good') -> int:
        """
        Создание новой книги
        
        Args:
            owner_id (int): ID владельца книги
            title (str): Название книги
            author (str): Автор книги
            genre (str): Жанр книги
            year (int): Год издания
            description (str): Описание книги
            isbn (str): ISBN книги
            language (str): Язык книги
            condition (str): Состояние книги
            
        Returns:
            int: ID созданной книги
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO books (owner_id, title, author, genre, year, 
                                 description, isbn, language, condition)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (owner_id, title, author, genre, year, description, isbn, language, condition))
            
            book_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            log_database_operation("CREATE", "books", owner_id)
            return book_id
            
        except Exception as e:
            log_error(e, "create_book")
            raise
    
    def get_books_by_owner(self, owner_id: int) -> List[Dict]:
        """
        Получение всех книг владельца
        
        Args:
            owner_id (int): ID владельца
            
        Returns:
            List[Dict]: Список книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                WHERE b.owner_id = ?
                ORDER BY b.created_at DESC
            """, (owner_id,))
            
            books = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "books", owner_id)
            return books
            
        except Exception as e:
            log_error(e, "get_books_by_owner")
            raise
    
    def search_books(self, query: str, limit: int = 20) -> List[Dict]:
        """
        Поиск книг по названию или автору
        
        Args:
            query (str): Поисковый запрос
            limit (int): Максимальное количество результатов
            
        Returns:
            List[Dict]: Список найденных книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            search_query = f"%{query}%"
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                WHERE b.is_available = 1 
                AND (b.title LIKE ? OR b.author LIKE ?)
                ORDER BY b.created_at DESC
                LIMIT ?
            """, (search_query, search_query, limit))
            
            books = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "books_search")
            return books
            
        except Exception as e:
            log_error(e, "search_books")
            raise
    
    def get_book_by_id(self, book_id: int) -> Optional[Dict]:
        """
        Получение книги по ID
        
        Args:
            book_id (int): ID книги
            
        Returns:
            Dict: Данные книги или None
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                WHERE b.id = ?
            """, (book_id,))
            
            book = cursor.fetchone()
            conn.close()
            
            if book:
                log_database_operation("READ", "books")
                return dict(book)
            return None
            
        except Exception as e:
            log_error(e, "get_book_by_id")
            raise
    
    def update_book(self, book_id: int, **kwargs) -> bool:
        """
        Обновление данных книги
        
        Args:
            book_id (int): ID книги
            **kwargs: Поля для обновления
            
        Returns:
            bool: True если обновление прошло успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Добавляем updated_at
            kwargs['updated_at'] = datetime.now()
            
            set_clause = ", ".join([f"{key} = ?" for key in kwargs.keys()])
            values = list(kwargs.values()) + [book_id]
            
            cursor.execute(f"""
                UPDATE books SET {set_clause}
                WHERE id = ?
            """, values)
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("UPDATE", "books")
            return success
            
        except Exception as e:
            log_error(e, "update_book")
            raise
    
    def delete_book(self, book_id: int) -> bool:
        """
        Удаление книги
        
        Args:
            book_id (int): ID книги
            
        Returns:
            bool: True если удаление прошло успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM books WHERE id = ?", (book_id,))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("DELETE", "books")
            return success
            
        except Exception as e:
            log_error(e, "delete_book")
            raise
    
    # === CRUD операции для бронирований ===
    
    def create_booking(self, book_id: int, user_id: int, 
                      rental_start_date: datetime = None, notes: str = None) -> int:
        """
        Создание бронирования
        
        Args:
            book_id (int): ID книги
            user_id (int): ID пользователя
            rental_start_date (datetime): Дата начала аренды
            notes (str): Заметки
            
        Returns:
            int: ID созданного бронирования
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Вычисляем дату окончания аренды
            if rental_start_date:
                rental_end_date = rental_start_date + timedelta(days=14)  # 14 дней аренды
            else:
                rental_end_date = None
            
            cursor.execute("""
                INSERT INTO bookings (book_id, user_id, rental_start_date, rental_end_date, notes)
                VALUES (?, ?, ?, ?, ?)
            """, (book_id, user_id, rental_start_date, rental_end_date, notes))
            
            booking_id = cursor.lastrowid
            
            # Помечаем книгу как недоступную
            cursor.execute("UPDATE books SET is_available = 0 WHERE id = ?", (book_id,))
            
            conn.commit()
            conn.close()
            
            log_database_operation("CREATE", "bookings", user_id)
            return booking_id
            
        except Exception as e:
            log_error(e, "create_booking")
            raise
    
    def get_user_bookings(self, user_id: int) -> List[Dict]:
        """
        Получение бронирований пользователя
        
        Args:
            user_id (int): ID пользователя
            
        Returns:
            List[Dict]: Список бронирований
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT bk.*, b.title, b.author, u.username, u.first_name
                FROM bookings bk
                JOIN books b ON bk.book_id = b.id
                JOIN users u ON b.owner_id = u.id
                WHERE bk.user_id = ?
                ORDER BY bk.booking_date DESC
            """, (user_id,))
            
            bookings = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "bookings", user_id)
            return bookings
            
        except Exception as e:
            log_error(e, "get_user_bookings")
            raise

    def get_user_active_bookings(self, user_id: int) -> List[Dict]:
        """
        Получение только активных бронирований пользователя (исключая отмененные)
        
        Args:
            user_id (int): ID пользователя
            
        Returns:
            List[Dict]: Список активных бронирований
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT bk.*, b.title, b.author, u.username, u.first_name
                FROM bookings bk
                JOIN books b ON bk.book_id = b.id
                JOIN users u ON b.owner_id = u.id
                WHERE bk.user_id = ? AND bk.status != 'cancelled'
                ORDER BY bk.booking_date DESC
            """, (user_id,))
            
            bookings = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "bookings_active", user_id)
            return bookings
            
        except Exception as e:
            log_error(e, "get_user_active_bookings")
            raise
    
    def cancel_booking(self, booking_id: int) -> bool:
        """
        Отмена бронирования
        
        Args:
            booking_id (int): ID бронирования
            
        Returns:
            bool: True если отмена прошла успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Получаем данные бронирования
            cursor.execute("SELECT book_id FROM bookings WHERE id = ?", (booking_id,))
            booking = cursor.fetchone()
            
            if not booking:
                return False
            
            # Обновляем статус бронирования
            cursor.execute("""
                UPDATE bookings SET status = 'cancelled'
                WHERE id = ?
            """, (booking_id,))
            
            # Делаем книгу доступной
            cursor.execute("UPDATE books SET is_available = 1 WHERE id = ?", (booking['book_id'],))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("UPDATE", "bookings")
            return success
            
        except Exception as e:
            log_error(e, "cancel_booking")
            raise

    def get_booking_by_id(self, booking_id: int) -> Optional[Dict]:
        """
        Получить бронирование по ID

        Args:
            booking_id (int): ID бронирования

        Returns:
            Dict | None: запись бронирования
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT bk.*, b.title, b.author
                FROM bookings bk
                LEFT JOIN books b ON bk.book_id = b.id
                WHERE bk.id = ?
                """,
                (booking_id,)
            )
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            log_error(e, "get_booking_by_id")
            raise

    # === CRUD операции для аренды ===
    
    def create_rental(self, book_id: int, renter_id: int, owner_id: int,
                     start_date: datetime = None, end_date: datetime = None,
                     notes: str = None) -> int:
        """
        Создание записи об аренде
        
        Args:
            book_id (int): ID книги
            renter_id (int): ID арендатора
            owner_id (int): ID владельца
            start_date (datetime): Дата начала аренды
            end_date (datetime): Дата окончания аренды
            notes (str): Заметки
            
        Returns:
            int: ID созданной записи аренды
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if not start_date:
                start_date = datetime.now()
            
            cursor.execute("""
                INSERT INTO rentals (book_id, renter_id, owner_id, start_date, end_date, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (book_id, renter_id, owner_id, start_date, end_date, notes))
            
            rental_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            log_database_operation("CREATE", "rentals", renter_id)
            return rental_id
            
        except Exception as e:
            log_error(e, "create_rental")
            raise
    
    def get_user_rentals(self, user_id: int, as_renter: bool = True) -> List[Dict]:
        """
        Получение аренды пользователя
        
        Args:
            user_id (int): ID пользователя
            as_renter (bool): True - как арендатор, False - как владелец
            
        Returns:
            List[Dict]: Список аренды
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if as_renter:
                column = "renter_id"
                join_table = "owner"
                join_column = "b.owner_id"
            else:
                column = "owner_id"
                join_table = "renter"
                join_column = "r.renter_id"
            
            cursor.execute(f"""
                SELECT r.*, b.title, b.author, u.username, u.first_name
                FROM rentals r
                JOIN books b ON r.book_id = b.id
                JOIN users u ON {join_column} = u.id
                WHERE r.{column} = ?
                ORDER BY r.start_date DESC
            """, (user_id,))
            
            rentals = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "rentals", user_id)
            return rentals
            
        except Exception as e:
            log_error(e, "get_user_rentals")
            raise
    
    def complete_rental(self, rental_id: int, actual_return_date: datetime = None) -> bool:
        """
        Завершение аренды
        
        Args:
            rental_id (int): ID аренды
            actual_return_date (datetime): Фактическая дата возврата
            
        Returns:
            bool: True если завершение прошло успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            if not actual_return_date:
                actual_return_date = datetime.now()
            
            # Обновляем статус аренды
            cursor.execute("""
                UPDATE rentals SET status = 'completed', actual_return_date = ?
                WHERE id = ?
            """, (actual_return_date, rental_id))
            
            # Получаем book_id для обновления доступности
            cursor.execute("SELECT book_id FROM rentals WHERE id = ?", (rental_id,))
            rental = cursor.fetchone()
            
            if rental:
                # Делаем книгу доступной
                cursor.execute("UPDATE books SET is_available = 1 WHERE id = ?", (rental['book_id'],))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("UPDATE", "rentals")
            return success
            
        except Exception as e:
            log_error(e, "complete_rental")
            raise

    # === Дополнительные функции ===
    
    def get_all_books(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """
        Получение всех книг с пагинацией
        
        Args:
            limit (int): Максимальное количество записей
            offset (int): Смещение
            
        Returns:
            List[Dict]: Список книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                ORDER BY b.created_at DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))
            
            books = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "books_all")
            return books
            
        except Exception as e:
            log_error(e, "get_all_books")
            raise
    
    def get_available_books(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        """
        Получение только доступных книг с пагинацией
        
        Args:
            limit (int): Максимальное количество записей
            offset (int): Смещение
            
        Returns:
            List[Dict]: Список доступных книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                WHERE b.is_available = 1
                ORDER BY b.created_at DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))
            
            books = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "books_available")
            return books
            
        except Exception as e:
            log_error(e, "get_available_books")
            raise
    
    def get_available_books_count(self) -> int:
        """
        Получение общего количества доступных книг
        
        Returns:
            int: Количество доступных книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM books WHERE is_available = 1")
            count = cursor.fetchone()[0]
            conn.close()
            
            log_database_operation("READ", "books_available_count")
            return count
            
        except Exception as e:
            log_error(e, "get_available_books_count")
            raise
    
    def get_books_by_genre(self, genre: str, limit: int = 20) -> List[Dict]:
        """
        Поиск книг по жанру
        
        Args:
            genre (str): Жанр книги
            limit (int): Максимальное количество результатов
            
        Returns:
            List[Dict]: Список найденных книг
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT b.*, u.username, u.first_name
                FROM books b
                JOIN users u ON b.owner_id = u.id
                WHERE b.genre = ? AND b.is_available = 1
                ORDER BY b.created_at DESC
                LIMIT ?
            """, (genre, limit))
            
            books = [dict(row) for row in cursor.fetchall()]
            conn.close()
            
            log_database_operation("READ", "books_genre")
            return books
            
        except Exception as e:
            log_error(e, "get_books_by_genre")
            raise
    
    def get_user_statistics(self, user_id: int) -> Dict:
        """
        Получение статистики пользователя
        
        Args:
            user_id (int): ID пользователя
            
        Returns:
            Dict: Статистика пользователя
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Количество книг пользователя
            cursor.execute("SELECT COUNT(*) FROM books WHERE owner_id = ?", (user_id,))
            books_count = cursor.fetchone()[0]
            
            # Количество активных бронирований
            cursor.execute("SELECT COUNT(*) FROM bookings WHERE user_id = ? AND status = 'pending'", (user_id,))
            pending_bookings = cursor.fetchone()[0]
            
            # Количество завершенных аренд как арендатор
            cursor.execute("SELECT COUNT(*) FROM rentals WHERE renter_id = ? AND status = 'completed'", (user_id,))
            completed_rentals = cursor.fetchone()[0]
            
            # Количество активных аренд
            cursor.execute("SELECT COUNT(*) FROM rentals WHERE renter_id = ? AND status = 'active'", (user_id,))
            active_rentals = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'books_count': books_count,
                'pending_bookings': pending_bookings,
                'completed_rentals': completed_rentals,
                'active_rentals': active_rentals
            }
            
        except Exception as e:
            log_error(e, "get_user_statistics")
            raise
    
    def get_system_statistics(self) -> Dict:
        """
        Получение общей статистики системы
        
        Returns:
            Dict: Статистика системы
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            # Общее количество пользователей
            cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
            total_users = cursor.fetchone()[0]
            
            # Общее количество книг
            cursor.execute("SELECT COUNT(*) FROM books")
            total_books = cursor.fetchone()[0]
            
            # Доступные книги
            cursor.execute("SELECT COUNT(*) FROM books WHERE is_available = 1")
            available_books = cursor.fetchone()[0]
            
            # Активные бронирования
            cursor.execute("SELECT COUNT(*) FROM bookings WHERE status = 'pending'")
            active_bookings = cursor.fetchone()[0]
            
            # Активные аренды
            cursor.execute("SELECT COUNT(*) FROM rentals WHERE status = 'active'")
            active_rentals = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                'total_users': total_users,
                'total_books': total_books,
                'available_books': available_books,
                'active_bookings': active_bookings,
                'active_rentals': active_rentals
            }
            
        except Exception as e:
            log_error(e, "get_system_statistics")
            raise

    def get_rental_by_id(self, rental_id: int) -> Optional[Dict]:
        """
        Получить аренду по ID
        
        Args:
            rental_id (int): ID аренды
            
        Returns:
            Dict | None: запись аренды
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT r.*, b.title, b.author
                FROM rentals r
                LEFT JOIN books b ON r.book_id = b.id
                WHERE r.id = ?
                """,
                (rental_id,)
            )
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            log_error(e, "get_rental_by_id")
            raise

    def update_booking_status(self, booking_id: int, status: str) -> bool:
        """
        Обновить статус бронирования
        
        Args:
            booking_id (int): ID бронирования
            status (str): Новый статус
            
        Returns:
            bool: True если обновление прошло успешно
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                UPDATE bookings SET status = ?
                WHERE id = ?
            """, (status, booking_id))
            
            success = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            if success:
                log_database_operation("UPDATE", "bookings")
            return success
            
        except Exception as e:
            log_error(e, "update_booking_status")
            raise


# Глобальный экземпляр менеджера базы данных
db = DatabaseManager()

