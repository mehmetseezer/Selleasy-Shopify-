from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler
from bs4 import BeautifulSoup
from models.product import Product, Rating, Review, Reviewer
import re
import requests
from typing import Optional


class KudosHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        print('Kudos Handler Çalışıyor...')

        # Kudos script kontrolü
        kudos_found = any(
            'kudosi-ali-reviews' in script.get('src', '') or 'alireviews-box.min.js' in script.get('src', '')
            for script in soup.find_all('script')
        )
        if not kudos_found:
            print('Bu site Kudos kullanmıyor.')
            return None

        print('Bu site Kudos kullanıyor.')

        # Product ID bul
        product_id = None
        st_script = soup.find('script', id='__st')
        if st_script and st_script.string:
            match = re.search(r'"rid"\s*:\s*(\d+)', st_script.string)
            if match:
                product_id = match.group(1)
                print(f"Product ID: {product_id}")
            else:
                print("Product ID bulunamadı.")
                return None
        else:
            print("__st scripti bulunamadı.")
            return None

        # Shopify shop adı bul
        shopify_shop = None
        for script in soup.find_all('script'):
            if script.string and 'Shopify.shop' in script.string:
                match = re.search(r'Shopify\.shop\s*=\s*"([^"]+)"', script.string)
                if match:
                    shopify_shop = match.group(1)
                    print(f"Shopify Shop: {shopify_shop}")
                    break
        if not shopify_shop:
            print("Shopify.shop bilgisi bulunamadı.")
            return None

        # Reviews çekme
        reviews_url = (
            "https://pub.kudosi.ai/storefront/reviews?"
            f"shop_domain={shopify_shop}&"
            f"product_ids={product_id}&"
            "sort_by=by_date&"
            "widget_type=review_box"
        )

        reviews: list[Review] = []
        try:
            resp = requests.get(reviews_url)
            resp.raise_for_status()
            data = resp.json()

            for item in data.get("reviews", []):
                reviewer = Reviewer(
                    display_name=item.get("author", ""),
                    is_verified=False
                )

                review = Review(
                    title="",
                    body=item.get("content", ""),
                    rating=int(item.get("star", 0)),
                    reviewer=reviewer,
                    date_created=item.get("created_at", "")
                )
                reviews.append(review)

            print(f"{len(reviews)} adet yorum eklendi.")
        except requests.RequestException as e:
            print(f"Review API hatası: {e}")

        # Rating çekme
        rating_url = (
            "https://pub.kudosi.ai/storefront/star-rating?"
            f"shop_domain={shopify_shop}&"
            f"product_ids={product_id}"
        )

        rating = Rating()
        try:
            resp = requests.get(rating_url)
            resp.raise_for_status()
            rating_data = resp.json().get("data", {}).get(product_id, {})
            rating = Rating(
                average=float(rating_data.get("average_rating", 0.0)),
                total_ratings=int(rating_data.get("review_number", 0))
            )
            print(f"Rating: {rating.average} ({rating.total_ratings} yorum)")
        except requests.RequestException as e:
            print(f"Rating API hatası: {e}")

        # Ürünü oluştur
        product = Product(
            reviews=reviews,
            rating=rating
        )

        return product
