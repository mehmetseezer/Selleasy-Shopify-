import json
import requests
from bs4 import BeautifulSoup
from typing import Optional, Dict, Any
from models.product import Product, Review, Rating, Reviewer
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler 


class OkendoHandler(ReviewSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Product:
        """Handle Okendo reviews extraction from Shopify product pages."""
        print('Okendo Handler Çalışıyor...')
        
        product = Product()
        
        try:
            # 1. Okendo subscriber ID'yi çek
            subscriber_id = self._extract_subscriber_id(soup)
            if not subscriber_id:
                return product
                
            # 2. Product ID veya Group ID'yi çek
            product_id, is_group_id = self._extract_product_or_group_id(soup)
            if not product_id:
                return product

            # 3. API endpointini belirle
            base_url = self._determine_api_endpoint(subscriber_id, product_id, is_group_id)
            
            # 4. Review verilerini çek
            review_data = self._fetch_review_data(base_url)
            if not review_data:
                return product

            # 5. Verileri işle
            self._process_reviews(review_data, product)
            self._process_aggregate_data(review_data, product)

        except Exception as e:
            print(f"İşleme hatası: {str(e)}")
        
        return product

    def _extract_subscriber_id(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract subscriber ID from meta tag or JSON script tag."""
        # Önce meta tag'i kontrol et
        meta_tag = soup.find('meta', {'name': 'oke:subscriber_id'})
        if meta_tag and meta_tag.get('content'):
            return meta_tag.get('content')

        # Sonra script tag'ini kontrol et
        script_tag = soup.find('script', {'type': 'application/json', 'id': 'oke-reviews-settings'})
        if script_tag and script_tag.string:
            try:
                data = json.loads(script_tag.string)
                return data.get('subscriberId')
            except json.JSONDecodeError as e:
                print(f"JSON parse hatası (subscriberId çıkarma): {e}")
        
        return None

    def _extract_product_or_group_id(self, soup: BeautifulSoup) -> tuple[Optional[str], bool]:
        """
        Extract product ID or group ID from div attributes.
        Returns tuple of (id, is_group_id) where is_group_id is True if it's a group ID.
        """
        # Önce product ID'yi kontrol et
        div_tag = soup.find('div', {'data-oke-reviews-product-id': True})
        if div_tag:
            return (div_tag.get('data-oke-reviews-product-id'), False)
        
        # Sonra group ID'yi kontrol et
        div_tag = soup.find('div', {'data-oke-reviews-group-id': True})
        if div_tag:
            return (div_tag.get('data-oke-reviews-group-id'), True)
        
        return (None, False)

    def _determine_api_endpoint(self, subscriber_id: str, entity_id: str, is_group_id: bool) -> str:
        """Determine the correct API endpoint based on whether it's a product or group ID."""
        if is_group_id:
            return f"https://api.okendo.io/v1/stores/{subscriber_id}/collections/{entity_id}"
        return f"https://api.okendo.io/v1/stores/{subscriber_id}/products/{entity_id}"

    def _fetch_review_data(self, base_url: str) -> Optional[Dict[str, Any]]:
        """Fetch review data from Okendo API."""
        try:
            return {
                'aggregate': self._fetch_api(f"{base_url}/review_aggregate"),
                'reviews': self._fetch_api(f"{base_url}/reviews?limit=10&orderBy=has_media%20desc")
            }
        except Exception as e:
            print(f"Review verileri alınırken hata: {str(e)}")
            return None

    def _fetch_api(self, url: str) -> Optional[Dict[str, Any]]:
        """Generic API fetch method with error handling."""
        try:
            response = requests.get(
                url,
                timeout=10,
                headers={'User-Agent': 'Mozilla/5.0'}
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"API Hatası ({url}): {str(e)}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON Parse Hatası ({url}): {str(e)}")
            return None

    def _process_reviews(self, review_data: Dict[str, Any], product: Product) -> None:
        """Process individual reviews and add to product."""
        if not review_data.get('reviews', {}).get('reviews'):
            return

        for review in review_data['reviews']['reviews']:
            try:
                reviewer_data = review.get('reviewer', {})
                reviewer = Reviewer(
                    display_name=reviewer_data.get('displayName'),
                    is_verified=reviewer_data.get('isVerified', False)
                )

                product_review = Review(
                    title=review.get('title'),
                    body=review.get('body'),
                    rating=review.get('rating'),
                    reviewer=reviewer,
                    date_created=review.get('dateCreated')
                )
                
                product.reviews.append(product_review)
            except Exception as e:
                print(f"Review işlenirken hata: {str(e)}")
                continue

    def _process_aggregate_data(self, review_data: Dict[str, Any], product: Product) -> None:
        """Process aggregate review data and calculate average rating."""
        aggregate = review_data.get('aggregate', {}).get('reviewAggregate')
        if not aggregate:
            return

        try:
            review_count = aggregate.get('reviewCount')
            rating_total = aggregate.get('reviewRatingValuesTotal')
            
            if review_count and rating_total and review_count > 0:
                product.rating = Rating(
                    total_ratings=review_count,
                    average=rating_total / review_count
                )
        except Exception as e:
            print(f"Toplu veri işlenirken hata: {str(e)}")