import sqlite3
import os
import random

DB_PATH = "products.db"

# Категории мебельной фурнитуры Blum
CATEGORIES = [
    "Петли",
    "Выдвижные системы",
    "Подъемные механизмы",
    "Заглушки",
    "Ручки",
    "Крепеж",
    "Направляющие",
    "Амортизаторы"
]

# Примеры названий товаров Blum
PRODUCT_NAMES = {
    "Петли": [
        "Петля CLIP top BLUMOTION 110°",
        "Петля CLIP top BLUMOTION 155°",
        "Петля CLIP top 110°",
        "Петля CLIP top 155°",
        "Петля CLIP top BLUMOTION 95°",
        "Петля CLIP top 95°",
        "Петля CLIP top BLUMOTION 107°",
        "Петля CLIP top 107°"
    ],
    "Выдвижные системы": [
        "TANDEMBOX antaro 500",
        "TANDEMBOX antaro 600",
        "TANDEMBOX antaro 700",
        "TANDEMBOX antaro 800",
        "TANDEMBOX antaro 900",
        "TANDEMBOX antaro 1000",
        "TANDEMBOX antaro 1200",
        "TANDEMBOX antaro 1400"
    ],
    "Подъемные механизмы": [
        "AVENTOS HK-S",
        "AVENTOS HK-S XL",
        "AVENTOS HK-S TOP",
        "AVENTOS HK-S TOP XL",
        "AVENTOS HK-S TOP 90",
        "AVENTOS HK-S TOP 90 XL"
    ],
    "Заглушки": [
        "Заглушка для петли 35мм",
        "Заглушка для петли 26мм",
        "Заглушка декоративная круглая",
        "Заглушка декоративная квадратная",
        "Заглушка для выдвижной системы"
    ],
    "Ручки": [
        "Ручка IN-TEC 192",
        "Ручка IN-TEC 193",
        "Ручка IN-TEC 194",
        "Ручка IN-TEC 195",
        "Ручка IN-TEC 196"
    ],
    "Крепеж": [
        "Винт крепежный M6x12",
        "Винт крепежный M6x16",
        "Винт крепежный M6x20",
        "Шуруп саморез 4x16",
        "Шуруп саморез 4x20",
        "Шуруп саморез 5x25"
    ],
    "Направляющие": [
        "Направляющая TANDEM 500",
        "Направляющая TANDEM 600",
        "Направляющая TANDEM 700",
        "Направляющая TANDEM 800",
        "Направляющая TANDEM 900"
    ],
    "Амортизаторы": [
        "Амортизатор BLUMOTION для петли",
        "Амортизатор BLUMOTION для выдвижной системы",
        "Амортизатор BLUMOTION для подъемного механизма"
    ]
}


def get_db_connection():
    """Создает и возвращает соединение с базой данных"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Инициализирует базу данных и создает таблицу products"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)
    
    # Проверяем, есть ли уже данные
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    
    if count == 0:
        # Заполняем базу тестовыми данными
        fill_test_data(cursor)
        conn.commit()
        print(f"База данных инициализирована. Добавлено 100 тестовых товаров.")
    else:
        print(f"База данных уже содержит {count} товаров.")
    
    conn.close()


def fill_test_data(cursor):
    """Заполняет базу данных тестовыми товарами"""
    products = []
    
    for category in CATEGORIES:
        names = PRODUCT_NAMES.get(category, [f"Товар {category} {i}" for i in range(1, 15)])
        
        for i in range(12):  # Примерно 12 товаров на категорию
            name = random.choice(names)
            # Добавляем вариации для разнообразия
            if random.random() > 0.7:
                name = f"{name} (вариант {i+1})"
            
            # Генерируем цены в диапазоне от 50 до 5000 рублей
            price = round(random.uniform(50, 5000), 2)
            
            products.append((name, category, price))
    
    # Добавляем еще товары для достижения 100
    while len(products) < 100:
        category = random.choice(CATEGORIES)
        names = PRODUCT_NAMES.get(category, [f"Товар {category}"])
        name = random.choice(names)
        price = round(random.uniform(50, 5000), 2)
        products.append((name, category, price))
    
    cursor.executemany(
        "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
        products[:100]
    )


def list_products(limit=100, offset=0):
    """Возвращает список товаров"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, category, price FROM products ORDER BY id LIMIT ? OFFSET ?",
        (limit, offset)
    )
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products


def find_product(name_pattern):
    """Находит товары по совпадению имени (регистронезависимый поиск по названию)"""
    print(f"[DEBUG] Поиск товара по шаблону: '{name_pattern}'")
    conn = get_db_connection()
    cursor = conn.cursor()
    # Регистронезависимый поиск только по названию товара с LOWER()
    search_pattern = f"%{name_pattern}%"
    cursor.execute(
        """SELECT id, name, category, price
           FROM products
           WHERE LOWER(name) LIKE LOWER(?)
           ORDER BY id ASC""",
        (search_pattern,)
    )
    products = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return products


def find_product_by_id(product_id):
    """Находит товар по ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, category, price FROM products WHERE id = ?",
        (product_id,)
    )
    product = cursor.fetchone()
    conn.close()
    return dict(product) if product else None


def get_products_count():
    """Возвращает количество товаров в базе данных"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def add_product(name, category, price):
    """Добавляет новый товар"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
        (name, category, price)
    )
    product_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": product_id, "name": name, "category": category, "price": price}
