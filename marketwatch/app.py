import os
from flask import Flask, render_template, abort, request, redirect, url_for, session
from database import (
    init_db, get_products, get_product, get_price_history, 
    add_product, add_price, delete_product
)
from collector import extract_wb_id
from datetime import date

app = Flask(__name__)
app.secret_key = "super_secret_key_for_vkr"

@app.route("/")
def index():
    sort_by = request.args.get("sort", "newest")
    marketplace_filter = request.args.get("marketplace", "all")
    products = get_products(sort_by, marketplace_filter)
    return render_template("index.html", products=products, current_sort=sort_by, current_marketplace=marketplace_filter)

@app.route("/add", methods=["POST"])
def add_product_route():
    url = request.form.get("url", "").strip()
    if not url:
        return redirect(url_for("index"))
    
    if "wildberries" in url:
        marketplace = "Wildberries"
        nm_id = extract_wb_id(url)
        if not nm_id:
            return "Неверная ссылка WB", 400
        
        name = f"Товар WB (арт. {nm_id})"
        pid = add_product(name, marketplace, url)
        add_price(pid, 0, date.today().isoformat())
        
    elif "ozon" in url:
        return "Ozon пока не поддерживается", 400
    else:
        return "Поддерживаются только Wildberries и Ozon", 400

    return redirect(url_for("index"))

@app.route("/delete/<int:pid>", methods=["POST"])
def delete_product_route(pid):
    delete_product(pid)
    return redirect(url_for("index"))

@app.route("/product/<int:pid>")
def product(pid):
    p = get_product(pid)
    if p is None:
        abort(404)
    history = get_price_history(pid)
    dates = [row["date"] for row in history]
    prices = [row["price"] for row in history]
    
    valid_prices = [pr for pr in prices if pr > 0]
    min_price = min(valid_prices) if valid_prices else 0
    max_price = max(valid_prices) if valid_prices else 0
    
    return render_template("product.html", product=p, dates=dates, prices=prices, 
                           min_price=min_price, max_price=max_price)

# --- НОВЫЙ МАРШРУТ: СРАВНЕНИЕ ---
@app.route("/compare")
def compare():
    ids_str = request.args.get("ids", "")
    if not ids_str:
        return redirect(url_for("index"))
    
    ids = [int(i) for i in ids_str.split(",") if i.isdigit()]
    
    products_data = []
    all_dates = set()
    
    for pid in ids:
        p = get_product(pid)
        if p:
            history = get_price_history(pid)
            dates = [row["date"] for row in history]
            prices = [row["price"] for row in history]
            
            # Собираем все уникальные даты для общего графика
            all_dates.update(dates)
            
            products_data.append({
                "product": p,
                "dates": dates,
                "prices": prices
            })
    
    if not products_data:
        return redirect(url_for("index"))
    
    # Сортируем даты
    sorted_dates = sorted(list(all_dates))
    
    return render_template("compare.html", products=products_data, all_dates=sorted_dates)

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/developers")
def developers():
    return render_template("developers.html")

# --- ПАНЕЛЬ АДМИНИСТРАТОРА ---
@app.route("/admin", methods=["GET", "POST"])
def admin():
    error = None
    if request.method == "POST":
        password = request.form.get("password")
        if password == "admin123":
            session["is_admin"] = True
            return redirect(url_for("admin"))
        else:
            error = "Неверный пароль. Попробуйте снова."

    if not session.get("is_admin"):
        return f'''
        <!DOCTYPE html>
        <html>
        <head><title>Вход в админку</title><link rel="stylesheet" href="/static/style.css"></head>
        <body style="display:flex; justify-content:center; align-items:center; height:100vh;">
            <form method="POST" style="background:#fff; padding:30px; border-radius:16px; box-shadow:0 4px 15px rgba(0,0,0,0.1); border:1px solid #fbcfe8; width: 300px;">
                <h2 style="color:#4c1d95; margin-top:0; text-align:center;">Вход в панель</h2>
                <input type="password" name="password" placeholder="Введите пароль" style="padding:10px; border:1px solid #fbcfe8; border-radius:8px; width:100%; margin-bottom:15px; box-sizing:border-box;">
                <button type="submit" style="background:#db2777; color:white; padding:10px 20px; border:none; border-radius:8px; cursor:pointer; width:100%; margin-bottom: 15px;">Войти</button>
                
                {f'<p style="color: red; text-align: center; font-size: 14px; margin: 0 0 15px 0;">{error}</p>' if error else ''}
                
                <a href="/" style="display:block; text-align:center; color:#db2777; text-decoration:none; font-size:14px;">← Вернуться на сайт</a>
            </form>
        </body>
        </html>
        '''
    
    return render_template("admin.html")

@app.route("/admin/update_prices")
def admin_update_prices():
    if not session.get("is_admin"):
        return "Доступ запрещен", 403
    import subprocess
    result = subprocess.run(["python", "collector.py"], capture_output=True, text=True)
    return f"<h3>Результат обновления цен:</h3><pre>{result.stdout}</pre><a href='/admin'>Назад в админку</a>"

@app.route("/admin/clear_db")
def admin_clear_db():
    if not session.get("is_admin"):
        return "Доступ запрещен", 403
    from database import get_connection
    conn = get_connection()
    conn.execute('DELETE FROM prices WHERE id NOT IN (SELECT MIN(id) FROM prices GROUP BY product_id, date)')
    conn.commit()
    conn.close()
    return "<h3>Дубликаты успешно удалены!</h3><a href='/admin'>Назад в админку</a>"

@app.route("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)