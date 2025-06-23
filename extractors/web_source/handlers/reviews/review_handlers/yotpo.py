import re
import json
import requests
from typing import Optional, Dict, List
from bs4 import BeautifulSoup
from models.product import Product, BasicInfo, Review, Rating, Reviewer
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler


class YotpoHandler(ReviewSourceHandler):
    def __init__(self):
        self.base_api_url: str = "https://api-cdn.yotpo.com/v3/storefront/store"
        self.yotpo_data: Dict[str, str] = {}
        self.ratings: Optional[Rating] = None
        self.reviews: List[Review] = []

    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        try:
            if not self._detect_yotpo(soup):
                return None

            if self.yotpo_data.get('widget_code') and self.yotpo_data.get('product_id'):
                self._fetch_ratings()
                self._fetch_reviews()
                return Product(reviews=self.reviews, rating=self.ratings)

            return None
        except Exception as e:
            print(f"Error in Yotpo handler: {str(e)}")
            return None

    def _detect_yotpo(self, soup: BeautifulSoup) -> bool:
        try:
            yotpo_script = soup.find('script', {
                'src': re.compile(r'cdn-widgetsrepository\.yotpo\.com'),
                'type': 'text/javascript'
            })
            
            if not yotpo_script:
                return False

            print('Yotpo integration detected')

            script_src = yotpo_script.get('src', '')
            yotpo_code = self._extract_yotpo_code(script_src)
            product_id = self._find_yotpo_product_id(soup)

            if not yotpo_code or not product_id:
                print(f"Missing required Yotpo data - code: {bool(yotpo_code)}, product_id: {bool(product_id)}")
                return False

            self.yotpo_data = {
                'widget_code': yotpo_code,
                'product_id': product_id
            }

            print(f'Yotpo data retrieved: {self.yotpo_data}')
            return True
            
        except Exception as e:
            print(f"Error detecting Yotpo: {str(e)}")
            return False

    @staticmethod
    def _extract_yotpo_code(script_url: str) -> Optional[str]:
        try:
            pattern = r'cdn-widgetsrepository\.yotpo\.com/v1/loader/([^/?]+)'
            match = re.search(pattern, script_url)
            return match.group(1) if match else None
        except Exception as e:
            print(f"Error extracting Yotpo code: {str(e)}")
            return None

    @staticmethod
    def _find_yotpo_product_id(soup: BeautifulSoup) -> Optional[str]:
        try:
            for element in soup.find_all(attrs={'data-yotpo-product-id': True}):
                return element.get('data-yotpo-product-id')
            return None
        except Exception as e:
            print(f"Error finding Yotpo product ID: {str(e)}")
            return None

    def _fetch_ratings(self) -> None:
        try:
            url = f"{self.base_api_url}/{self.yotpo_data['widget_code']}/product/{self.yotpo_data['product_id']}/ratings"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            bottomline = data.get('bottomline', {})
            
            self.ratings = Rating(
                total_ratings=bottomline.get('totalReviews', 0),
                average=bottomline.get('averageScore', 0)
            )
            
            print('Yotpo rating data successfully retrieved')
            
        except requests.exceptions.RequestException as e:
            print(f'Yotpo rating API error: {str(e)}')
            self.ratings = None
        except json.JSONDecodeError as e:
            print(f'Invalid JSON response from Yotpo ratings API: {str(e)}')
            self.ratings = None
        except Exception as e:
            print(f'Unexpected error fetching ratings: {str(e)}')
            self.ratings = None

    def _fetch_reviews(self) -> None:
        try:
            url = f"{self.base_api_url}/{self.yotpo_data['widget_code']}/product/{self.yotpo_data['product_id']}/reviews"
            params = {
                "page": 1,
                "perPage": 10,
                "sort": "smart,rating,date,images,badge"
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            self.reviews = [
                self._parse_review(review) for review in data.get('reviews', [])
            ]
            
            print(f"Successfully retrieved {len(self.reviews)} reviews.")
            
        except requests.exceptions.RequestException as e:
            print(f'Yotpo reviews API error: {str(e)}')
            self.reviews = []
        except json.JSONDecodeError as e:
            print(f'Invalid JSON response from Yotpo reviews API: {str(e)}')
            self.reviews = []
        except Exception as e:
            print(f'Unexpected error fetching reviews: {str(e)}')
            self.reviews = []

    @staticmethod
    def _parse_review(review_data: Dict) -> Review:
        user_data = review_data.get('user', {})
        
        return Review(
            title=review_data.get('title', ''),
            body=review_data.get('content', ''),
            rating=review_data.get('score', 0),
            reviewer=Reviewer(
                display_name=user_data.get('displayName', 'Anonymous'),
                is_verified=review_data.get('verifiedBuyer', False)
            ),
            date_created=review_data.get('createdAt', '')
        )

    @staticmethod
    def _extract_product_name(soup: BeautifulSoup) -> str:
        try:
            title_tag = soup.find('h1')
            return title_tag.text.strip() if title_tag else "Product name not found"
        except Exception as e:
            print(f"Error extracting product name: {str(e)}")
            return "Product name not found"

    @staticmethod
    def _extract_description(soup: BeautifulSoup) -> str:
        """Extracts product description from page"""
        try:
            desc = soup.find('meta', attrs={'name': 'description'})
            return desc.get('content', '') if desc else ""
        except Exception as e:
            print(f"Error extracting description: {str(e)}")
            return ""