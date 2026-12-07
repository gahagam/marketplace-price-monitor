from database import get_connection

def upgrade():
    conn = get_connection()
    try:
        conn.execute("ALTER TABLE products ADD COLUMN image_url TEXT")
        conn.commit()
        print("Колонка image_url успешно добавлена!")
    except Exception as e:
        print(f"Возможно, колонка уже существует (это нормально): {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    upgrade()