from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler
from bs4 import BeautifulSoup
import json
import re
import requests
import random
from models.product import Product, Review, Rating, Reviewer

class VitalsHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Product | None:
        print('Vitals Handler Çalışıyor...')

        # 1. Vitals kontrolü
        link_tag = soup.find("link", rel="preconnect", href="https://appsolve.io/")
        if not link_tag:
            print("Vitals sayfası değil, işlem sonlandırılıyor.")
            return None

        # 2. Script tag'den product_id (rid) çek
        script_tag = soup.find("script", id="__st")
        if not script_tag:
            print("Script tag bulunamadı.")
            return None

        try:
            match = re.search(r'var __st\s*=\s*(\{.*?\});', script_tag.string, re.DOTALL)
            if not match:
                print("Script içeriği doğru formatta değil.")
                return None

            st_data = json.loads(match.group(1))
            product_id = st_data.get("rid")
            page_url = st_data.get("pageurl", "")

            if not product_id:
                print("Product ID (rid) bulunamadı.")
                return None

            print(f"Product ID bulundu: {product_id}")

            # 3. Rastgele bir sayı üret (örnek: 9 haneli)
            random_number = random.randint(100000000, 999999999)

            # 4. API URL'sini oluştur
            api_url = f"https://appsolve.io/bundle/api/v2/sf/pr/prd/{random_number}/p1/{product_id}.json"
            print(f"API isteği yapılıyor: {api_url}")

            # 5. API isteği gönder
            response = requests.get(api_url)
            if response.status_code != 200:
                print(f"API isteği başarısız: {response.status_code}")
                return None

            data = response.json()
            print("API verisi alındı.")

            # 6. Rating bilgisi
            stats = data.get("reviewStats", {})
            rating = Rating(
                average=stats.get("s", 0.0),
                total_ratings=stats.get("r", 0)
            )

            # 7. Review'lar
            reviews = []
            for item in data.get("reviews", [])[:10]:
                review = Review(
                    title='',
                    body=item.get("review", ""),
                    rating=item.get("stars", 0),
                    reviewer=Reviewer(
                        display_name=item.get("name", ""),
                        is_verified=item.get("verified", False)
                    ),
                    date_created=item.get("date", "")
                )
                reviews.append(review)

            # 8. Product objesi oluştur
            product = Product(
                rating=rating,
                reviews=reviews
            )

            return product

        except Exception as e:
            print(f"Hata oluştu: {e}")
            return None
