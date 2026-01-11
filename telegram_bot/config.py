"""
Конфигурация бота
"""

import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token
TELEGRAM_API_TOKEN = os.getenv("TELEGRAM_API_TOKEN", "")

# GPTunnel API Key
GPTUNNEL_KEY = os.getenv("GPTUNNEL_KEY", "") or os.getenv("OPENAI_API_KEY", "")

# OpenAI API (через gptunnel.ru)
# Base URL для GPTunnel (OpenAI-совместимый API)
GPTUNNEL_BASE_URL = os.getenv("GPTUNNEL_BASE_URL", "https://gptunnel.ru/v1/")
OPENAI_API_KEY = GPTUNNEL_KEY

# MCP Server URL
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:5000")

# OpenAI Model
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

def validate_config():
    """Проверяет, что все необходимые переменные окружения установлены"""
    errors = []
    
    if not TELEGRAM_API_TOKEN:
        errors.append("TELEGRAM_API_TOKEN не установлен в .env файле")
    
    if not GPTUNNEL_KEY:
        errors.append("GPTUNNEL_KEY не установлен в .env файле")
    
    if errors:
        raise ValueError("\n".join(errors))
    
    return True
