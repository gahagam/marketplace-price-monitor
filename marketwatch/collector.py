from apify_client import ApifyClient
from datetime import date
from database import add_price, get_products, update_product_name, update_product_image, update_product_rating
import re

import os
from dotenv import load_dotenv
load_dotenv()
APIFY_TOKEN = os.getenv("APIFY_TOKEN")

def extract_wb_id(url):
    match = re.search(r'catalog/(\d+)', url)
    return match.group(1) if match else None

def collect_all():
    print("Начинаем импорт данных из последнего запуска Apify...")
    products = get_products()
    
    if not products:
        print("Нет товаров в базе.")
        return

    client = ApifyClient(APIFY_TOKEN)
    
    try:
        # Ищем последний успешный запуск
        runs = client.runs().list(limit=10, desc=True).items
        
        if not runs:
            print("Нет запусков в Apify. Запустите сбор вручную (Run now) или подождите расписания.")
            return
            
        last_run = None
        for run in runs:
            if run.status == "SUCCEEDED":
                last_run = run
                break
        
        if not last_run:
            print("Не найден успешный запуск. Возможно, Apify еще не завершил сбор.")
            return
            
        print(f"Найден успешный запуск. Дата: {last_run.started_at}")
        dataset_id = last_run.default_dataset_id
        
        found_count = 0
        for item in client.dataset(dataset_id).iterate_items():
            product_id_from_api = str(item.get("productId", ""))
            price = item.get("priceRub")
            real_name = item.get("productName")
            rating = item.get("rating")
            
            image_url = None
            image_urls = item.get("imageUrls")
            if image_urls and isinstance(image_urls, list) and len(image_urls) > 0:
                image_url = image_urls[0]
            
            if product_id_from_api and price:
                for p in products:
                    url = dict(p).get("url", "")
                    if url and product_id_from_api in url:
                        add_price(p["id"], float(price), date.today().isoformat())
                        
                        if real_name:
                            update_product_name(p["id"], real_name)
                        if image_url:
                            update_product_image(p["id"], image_url)
                        if rating:
                            update_product_rating(p["id"], float(rating))
                            
                        print(f"  {real_name or p['name']}: {price} Р - сохранено.")
                        found_count += 1
                        break
                        
        print(f"Импорт завершен. Обновлено товаров: {found_count}")
        
    except Exception as e:
        print(f"  Ошибка при импорте из Apify: {e}")

if __name__ == "__main__":
    collect_all()