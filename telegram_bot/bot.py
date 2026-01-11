#!/usr/bin/env python3
"""
Telegram бот для работы с базой данных товаров через MCP сервер
"""

import asyncio
import json
import re
from typing import Dict, Any

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from config import (
    TELEGRAM_API_TOKEN,
    GPTUNNEL_BASE_URL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    MCP_SERVER_URL,
    validate_config
)
from mcp_client import MCPClient

# OpenAI клиент для работы через GPTunnel
from openai import AsyncOpenAI

# Инициализируем OpenAI клиент
openai_client = AsyncOpenAI(
    api_key=OPENAI_API_KEY,
    base_url=GPTUNNEL_BASE_URL
)

# Инициализируем MCP клиент
mcp_client = MCPClient(MCP_SERVER_URL)

# Описания доступных инструментов для LLM
TOOLS_DESCRIPTION = """
Доступные инструменты MCP:

1. list_products(limit=100, offset=0) - Возвращает список всех товаров из базы данных
2. find_product(name) - Находит товары по совпадению имени (регистронезависимый поиск по названию)
3. find_product_by_id(id) - Находит товар по его уникальному ID
4. get_products_count() - Возвращает общее количество товаров в базе данных
5. add_product(name, category, price) - Добавляет новый товар в базу данных
6. calculate(expression) - Безопасный калькулятор для вычисления математических выражений

Примеры использования:
- "покажи все товары" → list_products()
- "найди петли" → find_product("петли")
- "найди товар с номером 5" → find_product_by_id(5)
- "сколько всего товаров" → get_products_count()
- "добавь заглушку для петли" → add_product("Заглушка для петли", "Заглушки", 150.0)
- "посчитай 100 * 5" → calculate("100 * 5")
"""


async def call_openai(messages: list) -> str:
    """Вызывает OpenAI API через gptunnel.ru используя библиотеку openai"""
    if not OPENAI_API_KEY:
        return "Ошибка: API ключ не установлен. Проверьте GPTUNNEL_KEY в .env файле."
    
    try:
        # Вызываем OpenAI API через GPTunnel
        response = await openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        if response.choices and len(response.choices) > 0:
            return response.choices[0].message.content
        else:
            return "Ошибка: Пустой ответ от API"
    
    except Exception as e:
        error_msg = str(e)
        # Более информативные сообщения об ошибках
        if "401" in error_msg or "Unauthorized" in error_msg:
            return f"Ошибка авторизации: Проверьте правильность GPTUNNEL_KEY в .env файле. {error_msg}"
        elif "429" in error_msg or "rate limit" in error_msg.lower():
            return f"Превышен лимит запросов: {error_msg}"
        elif "connection" in error_msg.lower() or "timeout" in error_msg.lower():
            return f"Ошибка подключения к API: {error_msg}. Проверьте интернет-соединение."
        else:
            return f"Ошибка при вызове API: {error_msg}"


def parse_tool_call(text: str) -> Dict[str, Any]:
    """Парсит вызов инструмента из текста LLM"""
    text_lower = text.lower()

    # Парсинг для list_products
    if 'list_products' in text_lower:
        limit_match = re.search(r'limit\s*=\s*(\d+)', text, re.IGNORECASE)
        limit = int(limit_match.group(1)) if limit_match else 100
        return {"tool": "list_products", "arguments": {"limit": limit, "offset": 0}}

    # Парсинг для find_product - более гибкий поиск
    find_patterns = [
        r'find_product\(["\']([^"\']+)["\']\)',
        r'find_product\(([^)]+)\)',  # Без кавычек
    ]
    for pattern in find_patterns:
        find_match = re.search(pattern, text, re.IGNORECASE)
        if find_match:
            name = find_match.group(1).strip().strip('"\'')
            if name:
                return {"tool": "find_product", "arguments": {"name": name}}

    # Парсинг для find_product_by_id
    id_patterns = [
        r'find_product_by_id\(["\']([^"\']+)["\']\)',
        r'find_product_by_id\(([^)]+)\)',
    ]
    for pattern in id_patterns:
        id_match = re.search(pattern, text, re.IGNORECASE)
        if id_match:
            id_str = id_match.group(1).strip().strip('"\'')
            try:
                product_id = int(id_str)
                return {"tool": "find_product_by_id", "arguments": {"id": product_id}}
            except ValueError:
                continue

    # Парсинг для get_products_count
    if 'get_products_count' in text_lower or ('сколько' in text_lower and 'товаров' in text_lower):
        return {"tool": "get_products_count", "arguments": {}}

    # Парсинг для add_product - более гибкий
    add_patterns = [
        r'add_product\(["\']([^"\']+)["\'],\s*["\']([^"\']+)["\'],\s*([\d.]+)\)',
        r'add_product\(([^,]+),\s*([^,]+),\s*([\d.]+)\)',
    ]
    for pattern in add_patterns:
        add_match = re.search(pattern, text, re.IGNORECASE)
        if add_match:
            name = add_match.group(1).strip().strip('"\'')
            category = add_match.group(2).strip().strip('"\'')
            try:
                price = float(add_match.group(3))
                return {
                    "tool": "add_product",
                    "arguments": {
                        "name": name,
                        "category": category,
                        "price": price
                    }
                }
            except ValueError:
                continue

    # Парсинг для calculate - более гибкий
    calc_patterns = [
        r'calculate\(["\']([^"\']+)["\']\)',
        r'calculate\(([^)]+)\)',
    ]
    for pattern in calc_patterns:
        calc_match = re.search(pattern, text, re.IGNORECASE)
        if calc_match:
            expression = calc_match.group(1).strip().strip('"\'')
            if expression:
                return {"tool": "calculate", "arguments": {"expression": expression}}

    return None


async def process_user_message(user_text: str) -> str:
    """Обрабатывает сообщение пользователя с помощью LLM и MCP инструментов"""
    
    # Системный промпт для LLM
    system_prompt = f"""Ты - помощник для работы с базой данных товаров мебельной фурнитуры Blum.

{TOOLS_DESCRIPTION}

ВАЖНО: Когда пользователь запрашивает информацию о товарах или хочет выполнить действие, ты ДОЛЖЕН вернуть ТОЛЬКО вызов функции без дополнительного текста в формате:
- list_products() или list_products(limit=50)
- find_product("название")
- add_product("название", "категория", цена)
- calculate("выражение")

Примеры:
- "покажи все товары" → list_products()
- "найди петли" → find_product("петли")
- "добавь заглушку, категория Заглушки, цена 150" → add_product("заглушка", "Заглушки", 150)
- "посчитай 100 * 5" → calculate("100 * 5")

Если запрос не требует вызова инструмента или непонятен, задай уточняющий вопрос или дай полезный ответ на русском языке.

Пользователь написал: {user_text}

Твой ответ (ТОЛЬКО вызов функции БЕЗ кавычек и дополнительного текста, или текст ответа, если инструмент не нужен):"""
    
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_text}
    ]
    
    # Получаем ответ от LLM
    llm_response = await call_openai(messages)
    
    # Пытаемся найти вызов инструмента в ответе
    tool_call = parse_tool_call(llm_response)
    
    if tool_call:
        # Вызываем MCP инструмент
        result = mcp_client.call_tool(tool_call["tool"], tool_call["arguments"])
        
        # Формируем финальный ответ с результатом
        if "error" in result:
            return f"❌ Ошибка: {result['error']}"
        
        tool_result = result.get("result", {})
        
        # Форматируем ответ в зависимости от инструмента
        if tool_call["tool"] == "list_products":
            products = tool_result if isinstance(tool_result, list) else []
            if not products:
                return "📦 Товары не найдены."
            
            response = f"📦 Найдено товаров: {len(products)}\n\n"
            for product in products[:20]:  # Показываем первые 20
                response += f"• {product['name']}\n"
                response += f"  Категория: {product['category']}\n"
                response += f"  Цена: {product['price']:.2f} руб.\n\n"
            
            if len(products) > 20:
                response += f"... и еще {len(products) - 20} товаров"
            
            return response
        
        elif tool_call["tool"] == "find_product":
            products = tool_result if isinstance(tool_result, list) else []
            if not products:
                return f"🔍 Товары по запросу '{tool_call['arguments']['name']}' не найдены."

            response = f"🔍 Найдено товаров: {len(products)}\n\n"
            for product in products:
                response += f"• {product['name']}\n"
                response += f"  Категория: {product['category']}\n"
                response += f"  Цена: {product['price']:.2f} руб.\n\n"

            return response

        elif tool_call["tool"] == "find_product_by_id":
            if isinstance(tool_result, dict) and "error" not in tool_result:
                product = tool_result
                return f"🔍 Найден товар по ID {tool_call['arguments']['id']}:\n\n" \
                       f"• {product['name']}\n" \
                       f"  Категория: {product['category']}\n" \
                       f"  Цена: {product['price']:.2f} руб."
            else:
                return f"❌ {tool_result.get('error', 'Товар не найден')}"

        elif tool_call["tool"] == "get_products_count":
            if isinstance(tool_result, dict) and "count" in tool_result:
                count = tool_result["count"]
                return f"📊 Всего товаров в базе данных: {count}"
            else:
                return "❌ Не удалось получить количество товаров"
        
        elif tool_call["tool"] == "add_product":
            product = tool_result
            return f"✅ Товар успешно добавлен!\n\n" \
                   f"ID: {product['id']}\n" \
                   f"Название: {product['name']}\n" \
                   f"Категория: {product['category']}\n" \
                   f"Цена: {product['price']:.2f} руб."
        
        elif tool_call["tool"] == "calculate":
            if "error" in tool_result:
                return f"❌ Ошибка вычисления: {tool_result['error']}"
            return f"🧮 Результат: {tool_result.get('result', 'N/A')}"
        
        else:
            return f"Результат: {json.dumps(tool_result, ensure_ascii=False, indent=2)}"
    
    else:
        # LLM вернул обычный ответ без вызова инструмента
        return llm_response


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    welcome_message = """👋 Привет! Я бот для работы с базой данных товаров мебельной фурнитуры Blum.

Я могу помочь вам:
• Показать все товары
• Найти товары по названию
• Добавить новый товар
• Выполнить математические вычисления

Просто напишите мне, что вы хотите сделать, например:
• "покажи все товары"
• "найди петли"
• "добавь заглушку для петли, категория Заглушки, цена 150"
• "посчитай 100 * 5"

Начнем! 🚀"""
    
    await update.message.reply_text(welcome_message)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """📖 Доступные команды:

/start - Начать работу с ботом
/help - Показать эту справку
/status - Проверить статус подключения к MCP серверу

Примеры запросов:
• "покажи все товары"
• "найди TANDEMBOX"
• "найди петли"
• "добавь заглушку для петли, категория Заглушки, цена 150"
• "посчитай 100 * 5 + 20"
"""
    await update.message.reply_text(help_text)


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /status"""
    is_healthy = mcp_client.health_check()
    if is_healthy:
        tools = mcp_client.list_tools()
        status_text = "✅ MCP сервер подключен и работает\n\n"
        status_text += f"Доступно инструментов: {len(tools)}\n"
        for tool in tools:
            status_text += f"• {tool['name']}\n"
    else:
        status_text = "❌ MCP сервер недоступен. Убедитесь, что сервер запущен на http://localhost:5000"
    
    await update.message.reply_text(status_text)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений"""
    user_text = update.message.text
    
    # Показываем индикатор печати
    await context.bot.send_chat_action(chat_id=update.effective_chat.id, action="typing")
    
    try:
        response = await process_user_message(user_text)
        await update.message.reply_text(response)
    except Exception as e:
        error_message = f"❌ Произошла ошибка при обработке запроса: {str(e)}\n\nПопробуйте еще раз или используйте /help для справки."
        await update.message.reply_text(error_message)


def main():
    """Главная функция запуска бота"""
    # Проверяем конфигурацию
    try:
        validate_config()
    except ValueError as e:
        print(f"Ошибка конфигурации: {e}")
        return
    
    # Проверяем подключение к MCP серверу
    if not mcp_client.health_check():
        print("⚠️  Внимание: MCP сервер недоступен. Убедитесь, что сервер запущен.")
    else:
        print("✅ MCP сервер подключен")
    
    # Создаем приложение
    application = Application.builder().token(TELEGRAM_API_TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("status", status))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("=" * 50)
    print("Telegram бот запущен")
    print("=" * 50)
    
    # Запускаем бота
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
