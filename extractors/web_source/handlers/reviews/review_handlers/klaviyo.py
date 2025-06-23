import requests
from bs4 import BeautifulSoup
from typing import List
from dataclasses import dataclass, field
from models.product import Product, Review, Rating, Reviewer
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler


class KlaviyoHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Product:
        print('Klaviyo Handler Çalışıyor...')

        # 1. product_id al
        widget_div = soup.find('div', class_='klaviyo-star-rating-widget')
        product_id = widget_div['data-id'] if widget_div and widget_div.has_attr('data-id') else None
        if not product_id:
            return Product()

        # 2. company_id al
        script_tag = soup.find('script', src=lambda x: x and "klaviyo.js?company_id=" in x)
        company_id = None
        if script_tag:
            try:
                company_id = script_tag['src'].split("company_id=")[1].split("&")[0]
            except IndexError:
                print("company_id ayrıştırılamadı.")
        if not company_id:
            return Product()

        # Ürün ve yorum bilgilerini çek
        product = Product()
        reviews: List[Review] = []
        rating = Rating()

        # 3. Yorum verisi çek (orijinal hali korundu)
        review_url = (
            f"https://fast.a.klaviyo.com/reviews/api/client_reviews/{product_id}/"
            f"?product_id={product_id}&company_id={company_id}&limit=5&offset=0&sort=3"
            f"&filter=&type=reviews&media=false&kl_review_uuid=&preferred_country=US&tz=Europe%2FIstanbul"
        )

        try:
            response = requests.get(review_url)
            response.raise_for_status()
            data = response.json()

            for item in data.get("reviews", []):
                reviewer = Reviewer(
                    display_name=item.get("author", ""),
                    is_verified=item.get("verified", False)
                )
                
                review = Review(
                    title=item.get("title", ""),
                    body=item.get("content", ""),
                    rating=item.get("rating", 0),
                    reviewer=reviewer,
                    date_created=item.get("created_at", "")
                )
                reviews.append(review)

            print(f"{len(reviews)} adet yorum alındı.")
        except requests.RequestException as e:
            print(f"Review verisi alınırken hata: {e}")
        except Exception as e:
            print(f"Beklenmeyen bir hata oluştu: {e}")

        # 4. Güncellenmiş Rating verisi çek
        rating_url = (
            f"https://fast.a.klaviyo.com/reviews/api/client_reviews/"
            f"?company_id={company_id}&products=%5B%22{product_id}%22%5D"
        )

        try:
            response = requests.get(rating_url)
            response.raise_for_status()
            data = response.json()

            # Yeni JSON yapısına göre rating bilgilerini al
            product_data = data.get("products", [{}])[0]
            rating = Rating(
                average=product_data.get("star_rating", 0.0),
                total_ratings=product_data.get("review_count", 0)
            )
            print(f"Rating bilgisi: {rating.average} puan, {rating.total_ratings} yorum.")
        except requests.RequestException as e:
            print(f"Rating verisi alınırken hata: {e}")
        except IndexError:
            print("Rating verisi alınırken ürün bilgisi bulunamadı.")
        except Exception as e:
            print(f"Rating verisi işlenirken beklenmeyen hata: {e}")

        # Product nesnesini oluştur
        product.rating = rating
        product.reviews = reviews

        return product