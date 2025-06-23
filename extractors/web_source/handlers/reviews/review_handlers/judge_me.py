import json
import re
from typing import Optional, List
from bs4 import BeautifulSoup
from utils.fetcher import get_json
from models.product import Product, Review, Reviewer, Rating
from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler 
import logging

# Set up logging
logger = logging.getLogger(__name__)

class JudgeMeHandler(ReviewSourceHandler):
    """Handler for extracting product reviews from Judge.me platform."""
    
    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        """Main method to handle Judge.me review extraction process.
        
        Args:
            soup: BeautifulSoup object of the product page
            
        Returns:
            Product object with reviews if successful, None otherwise
        """
        try:
            logger.info('Starting Judge.me review extraction')
            
            if not self._contains_judgeme(soup):
                logger.debug('No Judge.me content found on page')
                return None

            product = Product()
            
            # Extract required identifiers
            shopify_shop = self._extract_shopify_shop(soup)
            if not shopify_shop:
                logger.warning('Could not extract Shopify shop domain')
                return None

            jdgm_data_id = self._extract_jdgm_data_id(soup)
            if not jdgm_data_id:
                logger.warning('Could not extract Judge.me product ID')
                return None

            # Extract rating information
            self._extract_and_set_rating(soup, product)

            # Fetch and parse reviews
            response = self._fetch_judgeme_reviews(shopify_shop, jdgm_data_id)
            if not response or not response.get('html'):
                logger.warning('No review HTML content received from Judge.me API')
                return product

            product.reviews = self._parse_reviews(response['html'])
            logger.info(f'Successfully extracted {len(product.reviews)} reviews')
            
            return product

        except Exception as e:
            logger.error(f"Unexpected error in JudgeMeHandler: {str(e)}", exc_info=True)
            return product

    def _contains_judgeme(self, soup: BeautifulSoup) -> bool:
        """Check if page contains Judge.me content.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            True if Judge.me content is found, False otherwise
        """
        try:
            # Check both inline scripts and script tags with src attribute
            scripts = soup.find_all('script')
            return any(
                ('judge.me' in script.string if script.string else False) or
                (script.has_attr('src') and 'judge.me' in script['src'])
                for script in scripts
            )
        except Exception as e:
            logger.warning(f"Error checking Judge.me presence: {str(e)}")
            return False

    def _extract_shopify_shop(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract Shopify shop domain from page scripts.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            Shopify shop domain if found, None otherwise
        """
        try:
            for script in soup.find_all('script'):
                if script.string and 'Shopify.shop' in script.string:
                    match = re.search(r'Shopify\.shop\s*=\s*"([^"]+)"', script.string)
                    if match:
                        return match.group(1)
            return None
        except Exception as e:
            logger.warning(f"Error extracting Shopify shop: {str(e)}")
            return None

    def _extract_jdgm_data_id(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract Judge.me product ID from widget div.
        
        Args:
            soup: BeautifulSoup object of the page
            
        Returns:
            Judge.me product ID if found, None otherwise
        """
        try:
            jdgm_widget = soup.find('div', class_='jdgm-widget')
            if jdgm_widget:
                return jdgm_widget.get('data-id') or jdgm_widget.get('data-product-id')
            return None
        except Exception as e:
            logger.warning(f"Error extracting Judge.me data ID: {str(e)}")
            return None

    def _extract_and_set_rating(self, soup: BeautifulSoup, product: Product) -> None:
        """Extract average rating and set it on the product object.
        
        Args:
            soup: BeautifulSoup object of the page
            product: Product object to set rating on
        """
        try:
            print('Bismillah')
            widget = soup.find('div', class_='jdgm-rev-widg')
            if widget and widget.has_attr('data-average-rating'):
                product.rating = Rating(
                    average=float(widget['data-average-rating']),
                    total_ratings=widget['data-number-of-reviews']
                )
                logger.debug(f"Extracted rating: {product.rating}")
            else:
                logger.debug("Average rating widget not found")
        except (ValueError, KeyError) as e:
            logger.warning(f"Error parsing rating data: {str(e)}")

    def _fetch_judgeme_reviews(self, shop_domain: str, product_id: str) -> Optional[dict]:
        """Fetch reviews from Judge.me API.
        
        Args:
            shop_domain: Shopify shop domain
            product_id: Judge.me product ID
            
        Returns:
            API response dictionary if successful, None otherwise
        """
        try:
            url = "https://api.judge.me/reviews/reviews_for_widget"
            params = {
                "url": shop_domain,
                "shop_domain": shop_domain,
                "platform": "shopify",
                "page": 1,
                "per_page": 10,
                "product_id": product_id
            }
            response = get_json(url, params)
            logger.debug(f"Received API response: {bool(response)}")
            return response
        except Exception as e:
            logger.error(f"Error fetching Judge.me reviews: {str(e)}")
            return None

    def _parse_reviews(self, html_content: str) -> List[Review]:
        """Parse reviews from HTML content.
        
        Args:
            html_content: HTML string containing reviews
            
        Returns:
            List of Review objects
        """
        reviews = []
        if not html_content:
            return reviews

        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            for review_div in soup.find_all('div', class_='jdgm-rev'):
                try:
                    review = self._parse_single_review(review_div)
                    if review:
                        reviews.append(review)
                except Exception as e:
                    logger.warning(f"Skipping review due to parsing error: {str(e)}")
                    continue
            
            return reviews
            
        except Exception as e:
            logger.error(f"Error parsing reviews HTML: {str(e)}")
            return []

    def _parse_single_review(self, review_div) -> Optional[Review]:
        """Parse a single review div into a Review object.
        
        Args:
            review_div: BeautifulSoup div element containing a single review
            
        Returns:
            Review object if successful, None otherwise
        """
        try:
            # Extract rating
            rating_span = review_div.find('span', class_='jdgm-rev__rating')
            rating = len(rating_span.find_all('span', class_='jdgm-star jdgm--on')) if rating_span else 0
            
            # Extract title and body
            title = self._get_element_text(review_div, 'b', 'jdgm-rev__title')
            body = self._get_element_text(review_div, 'div', 'jdgm-rev__body')
            
            # Extract reviewer info
            reviewer_name = self._get_element_text(review_div, 'span', 'jdgm-rev__author')
            is_verified = review_div.get('data-verified-buyer', '').lower() == 'true'
            
            # Extract date
            timestamp_span = review_div.find('span', class_='jdgm-rev__timestamp')
            date_str = timestamp_span.get('data-content', '') if timestamp_span else ''
            
            # Create objects
            reviewer = Reviewer(
                display_name=reviewer_name,
                is_verified=is_verified
            )
            
            return Review(
                title=title,
                body=body,
                rating=rating,
                reviewer=reviewer,
                date_created=date_str
            )
            
        except Exception as e:
            logger.warning(f"Error parsing review: {str(e)}")
            return None

    def _get_element_text(self, parent, tag: str, class_name: str) -> str:
        """Helper method to safely extract text from an element.
        
        Args:
            parent: Parent BeautifulSoup element
            tag: HTML tag to find
            class_name: Class name of the element
            
        Returns:
            Extracted text or empty string if not found
        """
        element = parent.find(tag, class_=class_name)
        return element.get_text(strip=True) if element else ''