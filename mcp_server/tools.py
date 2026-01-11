import ast
import operator
from db import list_products, find_product, add_product, find_product_by_id, get_products_count

# Безопасные операции для калькулятора
SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval(node):
    """Безопасное вычисление AST узла"""
    if isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.BinOp):
        left = safe_eval(node.left)
        right = safe_eval(node.right)
        op = SAFE_OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Неподдерживаемая операция: {type(node.op)}")
        return op(left, right)
    elif isinstance(node, ast.UnaryOp):
        operand = safe_eval(node.operand)
        op = SAFE_OPERATORS.get(type(node.op))
        if op is None:
            raise ValueError(f"Неподдерживаемая операция: {type(node.op)}")
        return op(operand)
    else:
        raise ValueError(f"Неподдерживаемый узел AST: {type(node)}")


def calculate(expression):
    """Безопасный калькулятор без использования eval"""
    try:
        # Парсим выражение в AST
        tree = ast.parse(expression, mode='eval')
        
        # Проверяем, что это только выражение (не вызов функций, не присваивания и т.д.)
        if not isinstance(tree.body, (ast.BinOp, ast.UnaryOp, ast.Constant)):
            raise ValueError("Выражение должно содержать только математические операции")
        
        # Вычисляем безопасно
        result = safe_eval(tree.body)
        return {"expression": expression, "result": result}
    except SyntaxError as e:
        return {"error": f"Синтаксическая ошибка: {str(e)}"}
    except ValueError as e:
        return {"error": f"Ошибка: {str(e)}"}
    except Exception as e:
        return {"error": f"Неожиданная ошибка: {str(e)}"}


# MCP инструменты
MCP_TOOLS = [
    {
        "name": "list_products",
        "description": "Возвращает список всех товаров из базы данных. Может принимать параметры limit и offset для пагинации.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Максимальное количество товаров для возврата (по умолчанию 100)",
                    "default": 100
                },
                "offset": {
                    "type": "integer",
                    "description": "Смещение для пагинации (по умолчанию 0)",
                    "default": 0
                }
            }
        }
    },
    {
        "name": "find_product",
        "description": "Находит товары по совпадению имени. Ищет товары, содержащие указанную строку в названии (регистронезависимый поиск).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Строка для поиска в названии товара"
                }
            },
            "required": ["name"]
        }
    },
    {
        "name": "find_product_by_id",
        "description": "Находит товар по его уникальному ID.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "integer",
                    "description": "Уникальный идентификатор товара"
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "get_products_count",
        "description": "Возвращает общее количество товаров в базе данных.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "add_product",
        "description": "Добавляет новый товар в базу данных.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Название товара"
                },
                "category": {
                    "type": "string",
                    "description": "Категория товара"
                },
                "price": {
                    "type": "number",
                    "description": "Цена товара"
                }
            },
            "required": ["name", "category", "price"]
        }
    },
    {
        "name": "calculate",
        "description": "Безопасный калькулятор для вычисления математических выражений. Поддерживает операции: +, -, *, /, **, %",
        "inputSchema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Математическое выражение для вычисления (например: '2 + 2', '10 * 5', '100 / 4')"
                }
            },
            "required": ["expression"]
        }
    }
]


def execute_tool(tool_name, arguments):
    """Выполняет MCP инструмент"""
    if tool_name == "list_products":
        limit = arguments.get("limit", 100)
        offset = arguments.get("offset", 0)
        return list_products(limit, offset)

    elif tool_name == "find_product":
        name = arguments.get("name")
        if not name:
            return {"error": "Параметр 'name' обязателен"}
        return find_product(name)

    elif tool_name == "find_product_by_id":
        product_id = arguments.get("id")
        if product_id is None:
            return {"error": "Параметр 'id' обязателен"}
        try:
            product_id = int(product_id)
        except ValueError:
            return {"error": "ID должен быть числом"}
        product = find_product_by_id(product_id)
        if product is None:
            return {"error": f"Товар с ID {product_id} не найден"}
        return product

    elif tool_name == "get_products_count":
        return {"count": get_products_count()}

    elif tool_name == "add_product":
        name = arguments.get("name")
        category = arguments.get("category")
        price = arguments.get("price")
        if not all([name, category, price is not None]):
            return {"error": "Все параметры (name, category, price) обязательны"}
        return add_product(name, category, float(price))

    elif tool_name == "calculate":
        expression = arguments.get("expression")
        if not expression:
            return {"error": "Параметр 'expression' обязателен"}
        return calculate(expression)

    else:
        return {"error": f"Неизвестный инструмент: {tool_name}"}
