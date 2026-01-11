"""
Клиент для работы с MCP сервером
"""

import requests
import json
from typing import Dict, Any, Optional


class MCPClient:
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url.rstrip("/")
    
    def health_check(self) -> bool:
        """Проверяет доступность MCP сервера"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def list_tools(self) -> list:
        """Получает список доступных MCP инструментов"""
        try:
            response = requests.get(f"{self.base_url}/mcp/tools", timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get("tools", [])
            return []
        except Exception as e:
            print(f"Ошибка при получении списка инструментов: {e}")
            return []
    
    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Вызывает MCP инструмент"""
        try:
            payload = {
                "tool": tool_name,
                "arguments": arguments
            }
            response = requests.post(
                f"{self.base_url}/mcp/call",
                json=payload,
                timeout=10
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {
                    "error": f"Ошибка сервера: {response.status_code}",
                    "details": response.text
                }
        except requests.exceptions.ConnectionError:
            return {"error": "Не удалось подключиться к MCP серверу. Убедитесь, что сервер запущен."}
        except Exception as e:
            return {"error": f"Ошибка при вызове инструмента: {str(e)}"}
    
    def list_products(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """Получает список товаров"""
        return self.call_tool("list_products", {"limit": limit, "offset": offset})
    
    def find_product(self, name: str) -> Dict[str, Any]:
        """Находит товары по имени"""
        return self.call_tool("find_product", {"name": name})
    
    def add_product(self, name: str, category: str, price: float) -> Dict[str, Any]:
        """Добавляет новый товар"""
        return self.call_tool("add_product", {
            "name": name,
            "category": category,
            "price": price
        })
    
    def calculate(self, expression: str) -> Dict[str, Any]:
        """Вычисляет математическое выражение"""
        return self.call_tool("calculate", {"expression": expression})
