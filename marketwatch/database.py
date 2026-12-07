import sqlite3
import datetime

DB_PATH = 'prices.db'

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            marketplace TEXT NOT NULL,
            url TEXT,
            image_url TEXT,
            product_rating REAL
        );
        CREATE TABLE IF NOT EXISTS prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            price REAL NOT NULL,
            date TEXT NOT NULL,
            FOREIGN KEY (product_id) REFERENCES products(id)
        );
    """)
    conn.commit()
    conn.close()

def add_product(name, marketplace, url=None):
    conn = get_connection()
    cur = conn.execute("INSERT INTO products (name, marketplace, url) VALUES (?, ?, ?)", (name, marketplace, url))
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid

def add_price(product_id, price, date):
    conn = get_connection()
    existing = conn.execute(
        "SELECT id FROM prices WHERE product_id = ? AND date = ?", 
        (product_id, date)
    ).fetchone()
    
    if existing:
        conn.execute("UPDATE prices SET price = ? WHERE id = ?", (price, existing["id"]))
    else:
        conn.execute("INSERT INTO prices (product_id, price, date) VALUES (?, ?, ?)", (product_id, price, date))
    
    conn.commit()
    conn.close()

def get_products(sort_by="newest", marketplace_filter="all"):
    conn = get_connection()
    
    if sort_by == "price_asc":
        order_clause = "ORDER BY last_price ASC"
    elif sort_by == "price_desc":
        order_clause = "ORDER BY last_price DESC"
    else:
        order_clause = "ORDER BY p.id DESC"
        
    where_clause = ""
    params = []
    
    # Сначала yesterday (для подзапроса), потом фильтр (для WHERE)
    yesterday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    params.append(yesterday)
    
    if marketplace_filter != "all":
        where_clause = "WHERE p.marketplace = ?"
        params.append(marketplace_filter)
    
    query = f"""
        SELECT p.id, p.name, p.marketplace, p.url, p.image_url, p.product_rating,
               (SELECT price FROM prices WHERE product_id = p.id ORDER BY id DESC LIMIT 1) AS last_price,
               (SELECT price FROM prices WHERE product_id = p.id AND date = ? LIMIT 1) AS prev_price
        FROM products p 
        {where_clause}
        {order_clause}
    """
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return rows

def get_product(pid):
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
    conn.close()
    return row

def get_price_history(pid):
    conn = get_connection()
    rows = conn.execute("SELECT date, price FROM prices WHERE product_id = ? ORDER BY date", (pid,)).fetchall()
    conn.close()
    return rows

def delete_product(pid):
    conn = get_connection()
    conn.execute("DELETE FROM prices WHERE product_id = ?", (pid,))
    conn.execute("DELETE FROM products WHERE id = ?", (pid,))
    conn.commit()
    conn.close()

def update_product_name(pid, new_name):
    conn = get_connection()
    conn.execute("UPDATE products SET name = ? WHERE id = ?", (new_name, pid))
    conn.commit()
    conn.close()

def update_product_image(pid, image_url):
    conn = get_connection()
    conn.execute("UPDATE products SET image_url = ? WHERE id = ?", (image_url, pid))
    conn.commit()
    conn.close()

def update_product_rating(pid, rating):
    conn = get_connection()
    conn.execute("UPDATE products SET product_rating = ? WHERE id = ?", (rating, pid))
    conn.commit()
    conn.close()