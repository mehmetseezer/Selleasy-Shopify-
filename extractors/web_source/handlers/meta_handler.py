from extractors.web_source.handlers.web_source_handler import WebSourceHandler
from models.product import Product, BasicInfo, Pricing, SEO, Review
from bs4 import BeautifulSoup

class MetaHandler(WebSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Product:
        print('Meta Tagler çalıştı')
        meta_data = self._parse_meta_tags(soup)

        if not meta_data:
            return None

        # Meta taglerden gelen veriyi Product objesine dönüştür
        basic_info = BasicInfo(
            title=meta_data.get('title') or "",
            description=meta_data.get('description') or ""
        )

        pricing = Pricing(
            price=meta_data.get('price') or 0.0,
            currency=meta_data.get('currency') or ""
        )

        seo = SEO(
            meta_title=meta_data.get('title'),
            meta_description=meta_data.get('description')
        )

        product = Product(
            basic_info=basic_info,
            pricing=pricing,
            seo=seo,
        )

        return product

    def _parse_meta_tags(self, soup: BeautifulSoup):
        meta = {
            'title': soup.find('meta', property='og:title'),
            'description': soup.find('meta', property='og:description'),
            'price': soup.find('meta', property='product:price:amount'),
            'currency': soup.find('meta', property='product:price:currency'),
            'rating': soup.find('meta', property='og:rating:average'),
            'rating_count': soup.find('meta', property='og:rating:count')
        }

        return {
            'title': meta['title']['content'] if meta['title'] else None,
            'description': meta['description']['content'] if meta['description'] else None,
            'price': self._parse_price(meta['price']['content']) if meta['price'] else None,
            'currency': meta['currency']['content'] if meta['currency'] else None,
            'rating': self._parse_rating(meta['rating']['content']) if meta['rating'] else None,
            'rating_count': self._parse_int(meta['rating_count']['content']) if meta['rating_count'] else None
        } if any(meta.values()) else None

    def _parse_price(self, price: str):
        try:
            return float(price)
        except (ValueError, TypeError):
            return None

    def _parse_rating(self, rating: str):
        try:
            return float(rating)
        except (ValueError, TypeError):
            return None

    def _parse_int(self, value: str):
        try:
            return int(value)
        except (ValueError, TypeError):
            return None
