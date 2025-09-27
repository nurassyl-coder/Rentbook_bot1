"""
Скрипт инициализации базы данных RentBook
"""
import os
import sys
from database import DatabaseManager
from logger import setup_logger

def main():
    """
    Основная функция инициализации базы данных
    """
    try:
        # Настройка логирования
        logger = setup_logger()
        logger.info("Starting database initialization...")
        
        # Создание экземпляра менеджера БД
        db_manager = DatabaseManager()
        
        # Проверка существования файла БД
        if os.path.exists(db_manager.db_path):
            logger.info(f"Database file already exists: {db_manager.db_path}")
            logger.info("Using existing database")
        else:
            logger.info("Creating new database file")
        
        # Инициализация базы данных
        logger.info("Initializing database tables...")
        db_manager.init_database()
        
        logger.info("Database initialization completed successfully!")
        logger.info(f"Database file created: {db_manager.db_path}")
        
        # Проверка создания таблиц
        conn = db_manager.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        logger.info("Created tables:")
        for table in tables:
            logger.info(f"  - {table[0]}")
        
        conn.close()
        
    except Exception as e:
        logger.error(f"Database initialization failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()
