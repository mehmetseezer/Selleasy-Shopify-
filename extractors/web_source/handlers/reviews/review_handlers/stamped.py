import requests
from bs4 import BeautifulSoup
from typing import Optional, List
from models.product import Product, Review, Reviewer, Rating
import re
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler

class StampedHandler(ReviewSourceHandler):
    """Stamped.io yorumlarını işlemek için handler sınıfı"""
    
    STAMPED_SCRIPT_ID = "stamped-script-widget"
    REVIEWS_CONTAINER_CLASS = "stamped-reviews"
    REVIEW_ITEM_CLASS = "stamped-review"
    
    def _uses_stamped(self, soup: BeautifulSoup) -> bool:
        """Sayfanın Stamped kullanıp kullanmadığını kontrol eder"""
        return bool(soup.find("script", id=self.STAMPED_SCRIPT_ID))
    
    def _extract_api_key(self, soup: BeautifulSoup) -> Optional[str]:
        """Stamped API key'ini çıkarır"""
        script = soup.find("script", id=self.STAMPED_SCRIPT_ID)
        return script.get("data-api-key") if script else None
    
    def _extract_product_id(self, soup: BeautifulSoup) -> Optional[str]:
        """Ürün ID'sini çıkarır"""
        badge = soup.find("span", class_="stamped-product-reviews-badge")
        return badge.get("data-id") if badge else None

    def _extract_store_url(self, soup: BeautifulSoup) -> Optional[str]:
        """Shopify.shop değerini script içinden regex ile çıkarır"""
        scripts = soup.find_all("script")
        for script in scripts:
            if script.string and "Shopify.shop" in script.string:
                match = re.search(r'Shopify\.shop\s*=\s*"([^"]+)"', script.string)
                if match:
                    return match.group(1)
        return None
    
    def _fetch_reviews_data(self, api_key: str, product_id: str, store_url: str) -> Optional[dict]:
        """Stamped API'sinden yorum verilerini getirir"""
        url = f"https://stamped.io/api/widget?productId={product_id}&apiKey={api_key}&storeUrl={store_url}&take=10"
        
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"API isteği başarısız: {str(e)}")
            return None
    
    def _parse_reviews(self, widget_html: str) -> List[Review]:
        """HTML yorumlarını parse eder"""
        soup = BeautifulSoup(widget_html, "html.parser")
        reviews = []
        
        for review_div in soup.find_all("div", class_=self.REVIEW_ITEM_CLASS):
            try:
                review = Review(
                    title=self._clean_text(review_div.find("h3", class_="stamped-review-header-title")),
                    body=self._clean_text(review_div.find("p", class_="stamped-review-content-body")),
                    rating=int(review_div.get("data-rating", 0)),
                    reviewer=Reviewer(
                        display_name=self._clean_text(review_div.find("strong", class_="author")),
                        is_verified=bool(review_div.find("span", class_="stamped-verified-badge"))
                    ),
                    date_created=self._clean_text(review_div.find("div", class_="created"))
                )
                reviews.append(review)
            except Exception as e:
                print(f"Yorum parse hatası: {str(e)}")
                continue
                
        return reviews
    
    def _clean_text(self, element) -> str:
        """HTML elementinden temizlenmiş metni çıkarır"""
        return element.text.strip() if element else ""
    
    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        """Ana işleme metodu"""
        if not self._uses_stamped(soup):
            return None
            
        api_key = self._extract_api_key(soup)
        product_id = self._extract_product_id(soup)
        store_url = self._extract_store_url(soup)
        
        if not api_key or not product_id or not store_url:
            return None
            
        data = self._fetch_reviews_data(api_key, product_id, store_url)
        if not data:
            return None
            
        rating = Rating(
            average=float(data.get("rating", 0)),
            total_ratings=int(data.get("count", 0))
        )
        
        reviews = self._parse_reviews(data.get("widget", ""))
        
        return Product(
            rating=rating,
            reviews=reviews
        )
