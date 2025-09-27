# RentBook Bot API Documentation

## Описание
RentBook - это Telegram-бот для бронирования и аренды книг между пользователями.

## Основные функции

### Пользовательские функции
- 📚 **Добавление книг** - пользователи могут добавлять свои книги в каталог
- 🔍 **Поиск книг** - поиск по названию и автору
- 📋 **Бронирование** - бронирование доступных книг
- 📖 **Аренда** - система аренды с уведомлениями
- 👤 **Профиль** - просмотр статистики пользователя

### Административные функции
- 📊 **Статистика** - общая статистика системы
- 👥 **Управление пользователями** - просмотр списка пользователей
- 📚 **Модерация книг** - контроль добавленного контента
- 📢 **Рассылка** - массовые уведомления

## Команды бота

### Основные команды
- `/start` - Начать работу с ботом
- `/help` - Показать справку
- `/profile` - Просмотреть профиль
- `/cancel <id>` - Отменить бронирование

### Административные команды
- `/admin` - Открыть панель администратора (только для админов)

## Структура базы данных

### Таблица users
- `id` - Уникальный ID пользователя
- `telegram_id` - Telegram ID пользователя
- `username` - Username в Telegram
- `first_name` - Имя пользователя
- `last_name` - Фамилия пользователя
- `created_at` - Дата регистрации
- `is_active` - Статус активности

### Таблица books
- `id` - Уникальный ID книги
- `owner_id` - ID владельца книги
- `title` - Название книги
- `author` - Автор книги
- `genre` - Жанр книги
- `year` - Год издания
- `description` - Описание книги
- `isbn` - ISBN книги
- `language` - Язык книги
- `condition` - Состояние книги
- `is_available` - Доступность для аренды
- `created_at` - Дата добавления
- `updated_at` - Дата последнего обновления

### Таблица bookings
- `id` - Уникальный ID бронирования
- `book_id` - ID книги
- `user_id` - ID пользователя
- `status` - Статус бронирования (pending/active/cancelled)
- `booking_date` - Дата бронирования
- `rental_start_date` - Дата начала аренды
- `rental_end_date` - Дата окончания аренды
- `notes` - Заметки

### Таблица rentals
- `id` - Уникальный ID аренды
- `book_id` - ID книги
- `renter_id` - ID арендатора
- `owner_id` - ID владельца
- `start_date` - Дата начала аренды
- `end_date` - Дата окончания аренды
- `actual_return_date` - Фактическая дата возврата
- `status` - Статус аренды (active/completed)
- `notes` - Заметки

## API функций

### DatabaseManager
Основной класс для работы с базой данных.

#### Пользователи
- `create_user(telegram_id, username, first_name, last_name)` - Создать пользователя
- `get_user_by_telegram_id(telegram_id)` - Получить пользователя по Telegram ID
- `update_user(telegram_id, **kwargs)` - Обновить данные пользователя

#### Книги
- `create_book(owner_id, title, author, ...)` - Создать книгу
- `get_books_by_owner(owner_id)` - Получить книги владельца
- `search_books(query, limit)` - Поиск книг
- `get_book_by_id(book_id)` - Получить книгу по ID
- `update_book(book_id, **kwargs)` - Обновить данные книги
- `delete_book(book_id)` - Удалить книгу

#### Бронирования
- `create_booking(book_id, user_id, ...)` - Создать бронирование
- `get_user_bookings(user_id)` - Получить бронирования пользователя
- `cancel_booking(booking_id)` - Отменить бронирование
- `get_booking_by_id(booking_id)` - Получить бронирование по ID

#### Аренда
- `create_rental(book_id, renter_id, owner_id, ...)` - Создать аренду
- `get_user_rentals(user_id, as_renter)` - Получить аренду пользователя
- `complete_rental(rental_id, actual_return_date)` - Завершить аренду
- `get_rental_by_id(rental_id)` - Получить аренду по ID

#### Статистика
- `get_user_statistics(user_id)` - Статистика пользователя
- `get_system_statistics()` - Общая статистика системы

### NotificationManager
Менеджер уведомлений.

- `notify_new_booking(owner_id, book_title, renter_name)` - Уведомить о новом бронировании
- `notify_booking_cancelled(owner_id, book_title, renter_name)` - Уведомить об отмене
- `notify_rental_started(renter_id, book_title, owner_name, end_date)` - Уведомить о начале аренды
- `notify_rental_ended(renter_id, book_title)` - Уведомить о завершении аренды
- `notify_overdue_rental(renter_id, book_title, days_overdue)` - Уведомить о просрочке
- `notify_return_reminder(renter_id, book_title, days_left)` - Напомнить о возврате

### Cache
Система кэширования.

- `set(key, value, ttl)` - Сохранить в кэш
- `get(key)` - Получить из кэша
- `delete(key)` - Удалить из кэша
- `clear()` - Очистить кэш
- `cleanup_expired()` - Очистить истекшие записи

### PaginationManager
Менеджер пагинации.

- `create_paginated_message(user_id, items, title, page, ...)` - Создать сообщение с пагинацией
- `get_pagination_keyboard(user_id, callback_prefix, ...)` - Получить клавиатуру пагинации
- `handle_page_change(call, callback_prefix, ...)` - Обработать смену страницы

## Конфигурация

### Переменные окружения (.env)
- `BOT_TOKEN` - Токен Telegram бота (обязательно)
- `DATABASE_PATH` - Путь к файлу базы данных
- `LOG_LEVEL` - Уровень логирования
- `LOG_FILE` - Файл логов
- `ADMIN_USER_ID` - ID администратора
- `MAX_BOOKS_PER_USER` - Максимальное количество книг на пользователя
- `RENTAL_PERIOD_DAYS` - Период аренды в днях

## Логирование

Бот использует встроенную систему логирования Python с поддержкой:
- Логирования в файл
- Логирования в консоль
- Различных уровней логирования (DEBUG, INFO, WARNING, ERROR)
- Логирования действий пользователей
- Логирования операций с базой данных

## Обработка ошибок

Все функции включают обработку ошибок с логированием и отправкой понятных сообщений пользователям.

## Безопасность

- Проверка прав администратора
- Валидация входных данных
- Защита от SQL-инъекций через параметризованные запросы
- Ограничения на количество операций пользователя
