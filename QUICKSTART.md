# Быстрый старт

## Шаг 1: Установка зависимостей

### MCP Server
```bash
cd mcp_server
pip install -r requirements.txt
```

### Telegram Bot
```bash
cd telegram_bot
pip install -r requirements.txt
```

## Шаг 2: Настройка бота

1. Создайте бота через [@BotFather](https://t.me/BotFather)
2. Получите токен бота
3. Получите API ключ на [gptunnel.ru](https://gptunnel.ru)
4. Создайте файл `.env` в папке `telegram_bot`:
   ```bash
   cd telegram_bot
   copy env_example.txt .env
   ```
5. Откройте `.env` и заполните:
   ```
   TELEGRAM_API_TOKEN=ваш_токен
   GPTUNNEL_KEY=ваш_ключ
   ```

## Шаг 3: Запуск

### Терминал 1 - MCP Server
```bash
cd mcp_server
python server.py
```

Должно появиться:
```
MCP Server запущен
Сервер запущен на http://localhost:5000
```

### Терминал 2 - Telegram Bot
```bash
cd telegram_bot
python bot.py
```

Должно появиться:
```
Telegram бот запущен
```

## Шаг 4: Использование

1. Найдите вашего бота в Telegram
2. Отправьте `/start`
3. Попробуйте:
   - "покажи все товары"
   - "найди петли"
   - "добавь заглушку для петли, категория Заглушки, цена 150"
   - "посчитай 100 * 5"

## Устранение проблем

**Ошибка подключения к MCP серверу:**
- Убедитесь, что сервер запущен на порту 5000
- Проверьте команду `/status` в боте

**Ошибка при вызове LLM:**
- Проверьте правильность `GPTUNNEL_KEY` в `.env`
- Убедитесь, что у вас есть доступ к gptunnel.ru

**Бот не отвечает:**
- Проверьте `TELEGRAM_API_TOKEN` в `.env`
- Убедитесь, что бот запущен и нет ошибок в консоли
