import schedule
import time
import subprocess
import sys

def run_collector():
    print("\n[Автосбор] Запуск collector.py...")
    # Запускаем collector.py как отдельный процесс, чтобы он не блокировал планировщик
    result = subprocess.run([sys.executable, "collector.py"], capture_output=True, text=True)
    if result.returncode == 0:
        print("[Автосбор] Успешно завершено.")
        # Выводим то, что напечатал collector (например, цены)
        if result.stdout:
            print(result.stdout)
    else:
        print("[Автосбор] Ошибка при выполнении collector.py:")
        if result.stderr:
            print(result.stderr)

# --- НАСТРОЙКА РАСПИСАНИЯ ---
# Для теста: каждые 5 минут (раскомментируйте строку ниже)
# schedule.every(5).minutes.do(run_collector)

# Для реальной работы: каждый день в 12:00
schedule.every().day.at("12:00").do(run_collector)

print("Планировщик запущен. Ожидание задач...")
print("Сбор цен будет происходить ежедневно в 12:00.")
print("Для остановки нажмите Ctrl+C.")

# --- ЦИКЛ ОЖИДАНИЯ ---
while True:
    schedule.run_pending()
    time.sleep(60) # Проверяем расписание раз в минуту