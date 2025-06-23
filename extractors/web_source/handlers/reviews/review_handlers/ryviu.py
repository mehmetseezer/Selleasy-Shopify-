import re
import json
import requests
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler
from bs4 import BeautifulSoup
from models.product import Product, Review, Reviewer, Rating

# ---------------------------
# PARSE FONKSİYONU
# ---------------------------

def parse_ryviu_response(json_data) -> Product:
    product = Product()

    # Ratings
    ratings = json_data.get('ratings', {})
    product.rating.average = float(ratings.get('avg', 0))
    product.rating.total_ratings = int(ratings.get('count', 0))

    # Reviews
    reviews_data = json_data.get('reviews', [])
    for item in reviews_data:
        reviewer = Reviewer(display_name=item.get('author', '').strip())
        review = Review(
            title=item.get('title', ''),
            body=item.get('body_text', ''),
            rating=int(item.get('rating', 0)),
            reviewer=reviewer,
            date_created=item.get('created_at', '')
        )
        product.reviews.append(review)

    return product


# ---------------------------
# HANDLER SINIFI
# ---------------------------

class RyviuHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup):
        # 1) Ryviu script var mı kontrolü (src içinde 'ryviu.com' geçen herhangi bir script)
        scripts = soup.find_all('script', src=True)
        ryviu_script = None
        for script in scripts:
            src = script['src']
            if 'ryviu.com' in src:
                ryviu_script = script
                break

        if not ryviu_script:
            print("Ryviu script bulunamadı, işlem sonlandırılıyor.")
            return None
        print("Ryviu script bulundu, işlem devam ediyor.")

        # 2) Shopify.shop değerini al (sayfadaki inline scriptlerde arama)
        shopify_shop = None
        scripts_inline = soup.find_all('script', src=False)
        for script in scripts_inline:
            if script.string and 'Shopify.shop' in script.string:
                # Basit parse, örn: Shopify.shop = "advsound.myshopify.com";
                import re
                match = re.search(r'Shopify\.shop\s*=\s*"([^"]+)"', script.string)
                if match:
                    shopify_shop = match.group(1)
                    break
        
        if not shopify_shop:
            print("Shopify.shop değeri bulunamadı, işlem sonlandırılıyor.")
            return None
        print(f"Shopify.shop: {shopify_shop}")

        # 3) product_id almak için __st JSON'u parse et
        st_json = None
        for script in scripts_inline:
            if script.string and '__st=' in script.string:
                try:
                    # __st= JSON verisi örn:
                    # var __st={"a":13440375,...,"rid":6871913070661};
                    import re, json
                    match = re.search(r'__st=({.*?});', script.string, re.DOTALL)
                    if match:
                        json_str = match.group(1)
                        st_json = json.loads(json_str)
                        break
                except Exception as e:
                    print(f"__st JSON parse hatası: {e}")
                    continue
        
        if not st_json:
            print("__st JSON verisi bulunamadı, işlem sonlandırılıyor.")
            return None
        
        product_id = st_json.get('rid', 0)
        print(f"Product ID (rid): {product_id}")

        # 4) Ryviu API POST isteği yap
        url = 'https://app.ryviu.io/frontend/client/get-reviews-data?domain=' + shopify_shop
        payload = {
            "handle": "",  # Burayı yorumda "handle" değeri örn: "naipo-npmgun-k5-massage-gun"
            "product_id": product_id,
            "page": 1,
            "type": "load-more",
            "order": None,
            "filter": "all",
            "feature": False,
            "domain": shopify_shop,
            "platform": "shopify"
        }

        # Eğer handle değeri varsa onu da scriptlerden ya da başka yerden almak gerekebilir
        # Şimdilik boş bırakıyoruz, ya da dışardan parametre olarak verilebilir

        headers = {
            "Content-Type": "application/json"
        }

        import json
        response = requests.post(url, data=json.dumps(payload), headers=headers)
        if response.status_code != 200:
            print(f"Ryviu API isteği başarısız oldu: {response.status_code}")
            return None
        
        data = response.json()

        # 5) API cevabını dataclass modellerine parse et
        product = parse_ryviu_response(data)
        return product
