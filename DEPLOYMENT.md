# RentBook Bot - Руководство по развертыванию

## Требования

### Системные требования
- Python 3.9+
- SQLite 3
- Операционная система: Linux, macOS, Windows

### Зависимости
- pyTelegramBotAPI==4.14.0
- python-dotenv==1.0.0

## Установка

### 1. Клонирование проекта
```bash
git clone <repository-url>
cd rentbook-bot
```

### 2. Создание виртуального окружения
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# или
venv\Scripts\activate  # Windows
```

### 3. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 4. Настройка конфигурации
Создайте файл `.env` в корневой папке проекта:
```env
# Обязательные параметры
BOT_TOKEN=your_bot_token_here
ADMIN_USER_ID=your_telegram_user_id_here

# Опциональные параметры
DATABASE_PATH=database.db
LOG_LEVEL=INFO
LOG_FILE=bot.log
MAX_BOOKS_PER_USER=50
RENTAL_PERIOD_DAYS=14
```

### 5. Получение токена бота
1. Откройте Telegram и найдите @BotFather
2. Отправьте команду `/newbot`
3. Следуйте инструкциям для создания бота
4. Скопируйте полученный токен в файл `.env`

### 6. Получение ID администратора
1. Найдите @userinfobot в Telegram
2. Отправьте любое сообщение
3. Скопируйте ваш ID в файл `.env`

## Запуск

### Ручной запуск
```bash
python bot.py
```

### Запуск с помощью скрипта
```bash
chmod +x start_bot.sh
./start_bot.sh
```

## Развертывание на сервере

### Использование systemd (Linux)

1. Создайте файл сервиса `/etc/systemd/system/rentbook-bot.service`:
```ini
[Unit]
Description=RentBook Telegram Bot
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/rentbook-bot
Environment=PATH=/path/to/rentbook-bot/venv/bin
ExecStart=/path/to/rentbook-bot/venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

2. Активируйте и запустите сервис:
```bash
sudo systemctl daemon-reload
sudo systemctl enable rentbook-bot
sudo systemctl start rentbook-bot
```

3. Проверьте статус:
```bash
sudo systemctl status rentbook-bot
```

### Использование Docker

1. Создайте `Dockerfile`:
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "bot.py"]
```

2. Создайте `docker-compose.yml`:
```yaml
version: '3.8'

services:
  rentbook-bot:
    build: .
    restart: unless-stopped
    volumes:
      - ./database.db:/app/database.db
      - ./bot.log:/app/bot.log
      - ./.env:/app/.env
    environment:
      - BOT_TOKEN=${BOT_TOKEN}
      - ADMIN_USER_ID=${ADMIN_USER_ID}
```

3. Запустите контейнер:
```bash
docker-compose up -d
```

### Использование PM2 (Node.js процесс-менеджер)

1. Установите PM2:
```bash
npm install -g pm2
```

2. Создайте файл `ecosystem.config.js`:
```javascript
module.exports = {
  apps: [{
    name: 'rentbook-bot',
    script: 'venv/bin/python',
    args: 'bot.py',
    cwd: '/path/to/rentbook-bot',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G',
    env: {
      NODE_ENV: 'production'
    }
  }]
}
```

3. Запустите приложение:
```bash
pm2 start ecosystem.config.js
pm2 save
pm2 startup
```

## Мониторинг и логи

### Логи
- Логи сохраняются в файл `bot.log`
- Уровень логирования настраивается в `.env`
- Ротация логов может быть настроена с помощью logrotate

### Мониторинг
```bash
# Просмотр логов в реальном времени
tail -f bot.log

# Проверка статуса сервиса (systemd)
sudo systemctl status rentbook-bot

# Проверка процессов (PM2)
pm2 status
pm2 logs rentbook-bot
```

## Резервное копирование

### Автоматическое резервное копирование базы данных
Создайте скрипт `backup.sh`:
```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/path/to/backups"
DB_FILE="database.db"

mkdir -p $BACKUP_DIR
cp $DB_FILE $BACKUP_DIR/database_$DATE.db

# Удаление старых бэкапов (старше 30 дней)
find $BACKUP_DIR -name "database_*.db" -mtime +30 -delete
```

Добавьте в crontab:
```bash
# Резервное копирование каждый день в 2:00
0 2 * * * /path/to/backup.sh
```

## Обновление

### Обновление кода
1. Остановите бота
2. Сделайте резервную копию базы данных
3. Обновите код из репозитория
4. Установите новые зависимости (если есть)
5. Запустите бота

### Миграции базы данных
При изменении схемы базы данных:
1. Сделайте резервную копию
2. Выполните необходимые SQL-команды для обновления схемы
3. Перезапустите бота

## Безопасность

### Рекомендации
- Не храните токены в коде
- Используйте файрвол для ограничения доступа
- Регулярно обновляйте зависимости
- Мониторьте логи на предмет подозрительной активности
- Используйте HTTPS для webhook (если применяется)

### Переменные окружения
Убедитесь, что файл `.env` недоступен для чтения другими пользователями:
```bash
chmod 600 .env
```

## Устранение неполадок

### Частые проблемы

1. **Бот не отвечает**
   - Проверьте правильность токена
   - Убедитесь, что бот не заблокирован
   - Проверьте логи на ошибки

2. **Ошибки базы данных**
   - Проверьте права доступа к файлу БД
   - Убедитесь в целостности файла БД
   - Проверьте свободное место на диске

3. **Проблемы с зависимостями**
   - Переустановите зависимости: `pip install -r requirements.txt --force-reinstall`
   - Проверьте версию Python

### Логи и отладка
```bash
# Включение отладочного режима
export LOG_LEVEL=DEBUG

# Просмотр последних ошибок
grep ERROR bot.log | tail -20
```

## Производительность

### Оптимизация
- Используйте кэширование для часто запрашиваемых данных
- Регулярно очищайте старые логи
- Мониторьте использование памяти и CPU
- Используйте индексы в базе данных для оптимизации запросов

### Масштабирование
Для высоких нагрузок рассмотрите:
- Использование PostgreSQL вместо SQLite
- Горизонтальное масштабирование с балансировщиком нагрузки
- Кэширование с Redis
- Микросервисная архитектура
