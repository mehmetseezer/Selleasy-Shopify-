import re
import requests
from bs4 import BeautifulSoup
from typing import Optional
from models.product import Product, Reviewer, Review, Rating
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler



class LooxHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        product_id = self._extract_product_id(soup)
        if not product_id:
            print("Product ID not found.")
            return Product()

        # Create product early so we can set the rating
        product = Product()
        
        # Extract and set rating
        rating = self._extract_rating(soup)
        if rating:
            product.rating = rating

        review_data = self._fetch_loox_reviews(product_id)
        if review_data:
            product.reviews = self._parse_reviews(review_data)
            
        return product

    def _uses_loox(self, soup: BeautifulSoup) -> bool:
        for script in soup.find_all("script", src=True):
            print(script)
            if "loox.io" in script['src']:
                return True
        return False

    def _extract_product_id(self, soup: BeautifulSoup) -> Optional[str]:
        pattern = r'__st\s*=\s*({.*?});'
        script_tags = soup.find_all("script")

        for script in script_tags:
            if script.string:
                match = re.search(pattern, script.string, re.DOTALL)
                if match:
                    json_text = match.group(1)
                    rid_match = re.search(r'"rid"\s*:\s*(\d+)', json_text)
                    if rid_match:
                        return rid_match.group(1)
        return None

    def _extract_rating(self, soup: BeautifulSoup) -> Optional[Rating]:
        rating_div = soup.find('div', class_='loox-rating')
        if rating_div:
            try:
                average = float(rating_div.get('data-rating', 0))
                total = int(rating_div.get('data-raters', 0))
                return Rating(average=average, total_ratings=total)
            except (ValueError, TypeError):
                print("Error parsing rating data")
        return None

    def _fetch_loox_reviews(self, product_id: str) -> Optional[dict]:
        url = f"https://loox.io/widget/reviews?productId={product_id}&limit=10"
        try:
            response = requests.get(url)
            print(response)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Failed to fetch reviews. Status code: {response.status_code}")
        except Exception as e:
            print(f"Exception occurred while fetching reviews: {e}")
        return None

    def _parse_reviews(self, data: dict) -> list[Review]:
        reviews = []
        for item in data.get("reviews", []):
            review = Review(
                title=item.get('text', '')[0:20],
                body=item.get("text", ""),
                rating=item.get("rating", 0),
                reviewer=Reviewer(
                    display_name=item.get("name", ""),
                    is_verified=False
                ),
                date_created=''  # Not available in the response
            )
            reviews.append(review)
        return reviews