@echo off
cd /d C:\Users\Maria\marketwatch
call venv\Scripts\activate
python -c "from database import get_connection; conn = get_connection(); conn.execute('DELETE FROM prices WHERE id NOT IN (SELECT MIN(id) FROM prices GROUP BY product_id, date)'); conn.commit(); conn.close(); print('Дубликаты удалены!')"
pause