#!/usr/bin/env python3
"""
MCP Server для работы с базой данных товаров мебельной фурнитуры Blum
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from db import init_db
from tools import MCP_TOOLS, execute_tool
import json

app = Flask(__name__)
CORS(app)

# Инициализируем базу данных при запуске
init_db()


@app.route("/health", methods=["GET"])
def health():
    """Проверка работоспособности сервера"""
    return jsonify({"status": "ok"})


@app.route("/mcp/tools", methods=["GET"])
def list_tools():
    """Возвращает список доступных MCP инструментов"""
    return jsonify({"tools": MCP_TOOLS})


@app.route("/mcp/tools/<tool_name>", methods=["POST"])
def call_tool(tool_name):
    """Выполняет MCP инструмент"""
    try:
        data = request.get_json() or {}
        arguments = data.get("arguments", {})
        
        result = execute_tool(tool_name, arguments)
        
        return jsonify({
            "tool": tool_name,
            "result": result
        })
    except Exception as e:
        return jsonify({
            "tool": tool_name,
            "error": str(e)
        }), 500


@app.route("/mcp/call", methods=["POST"])
def mcp_call():
    """Универсальный endpoint для вызова MCP инструментов"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "Тело запроса пустое"}), 400
        
        tool_name = data.get("tool")
        if not tool_name:
            return jsonify({"error": "Параметр 'tool' обязателен"}), 400
        
        arguments = data.get("arguments", {})
        result = execute_tool(tool_name, arguments)
        
        return jsonify({
            "tool": tool_name,
            "arguments": arguments,
            "result": result
        })
    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


if __name__ == "__main__":
    print("=" * 50)
    print("MCP Server запущен")
    print("=" * 50)
    print("Доступные endpoints:")
    print("  GET  /health - проверка работоспособности")
    print("  GET  /mcp/tools - список доступных инструментов")
    print("  POST /mcp/tools/<tool_name> - вызов инструмента")
    print("  POST /mcp/call - универсальный вызов инструмента")
    print("=" * 50)
    print("Сервер запущен на http://localhost:5000")
    print("=" * 50)
    
    app.run(host="0.0.0.0", port=5000, debug=True)
