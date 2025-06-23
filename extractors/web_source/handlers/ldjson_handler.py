import json
import re
from typing import Optional, Dict, List, Union
from bs4 import BeautifulSoup
from models.product import Product, BasicInfo, Pricing, Media, Rating
from extractors.web_source.handlers.web_source_handler import WebSourceHandler


class LdJsonHandler(WebSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Optional[Product]:
        """JSON-LD verisini işleyerek Product nesnesine dönüştürür."""
        print('[LDJsonHandler] JSON-LD verisi işleniyor...')
        
        json_data = self._parse_json_ld(soup)
        if not json_data:
            return None

        return self._build_product(json_data)

    def _parse_json_ld(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Sayfadaki tüm JSON-LD scriptlerini tarar ve uygun olanı parse eder."""
        for script in soup.find_all('script', {'type': 'application/ld+json'}):
            try:
                if not script.string:
                    continue

                # JSON parse öncesi temizlik
                cleaned_content = re.sub(r'<\/', r'\\/', script.string.strip())
                data = json.loads(cleaned_content, strict=False)

                # Yoast SEO veya standart JSON-LD formatını dene
                product_data = self._parse_yoast_graph(data) or self._parse_standard_json_ld(data)
                if product_data:
                    return product_data

            except json.JSONDecodeError as e:
                print(f'[HATA] JSON parse hatası: {e}')
            except Exception as e:
                print(f'[HATA] Beklenmeyen hata: {e}')

        return None

    def _parse_yoast_graph(self, data: Dict) -> Optional[Dict]:
        """Yoast SEO'nun @graph formatını işler."""
        if not isinstance(data, dict) or '@graph' not in data:
            return None

        graph = data['@graph']
        product_node = next(
            (node for node in graph if self._is_product_node(node)),
            None
        )
        if not product_node:
            return None

        # Yardımcı metotlarla veriyi çıkar
        offer_node = self._find_graph_node(graph, product_node.get('offers'))
        image_node = self._find_graph_node(graph, product_node.get('image'))
        brand_node = self._find_graph_node(graph, product_node.get('brand'), {})

        return {
            'title': product_node.get('name'),
            'description': product_node.get('description'),
            'price': self._parse_price(offer_node.get('price')) if offer_node else None,
            'currency': offer_node.get('priceCurrency') if offer_node else None,
            'sku': product_node.get('sku'),
            'brand': brand_node.get('name'),
            'images': self._parse_images(image_node),
            'variants': self._parse_variants(graph, product_node.get('hasVariant', [])),
            'rating': self._parse_aggregate_rating(product_node.get('aggregateRating'))
        }

    def _parse_standard_json_ld(self, data: Union[Dict, List]) -> Optional[Dict]:
        """Standart JSON-LD formatını işler."""
        if isinstance(data, list):
            for item in data:
                result = self._parse_standard_json_ld(item)
                if result:
                    return result
            return None

        if not isinstance(data, dict) or data.get('@type') != 'Product':
            return None

        offers = data.get('offers', {})
        main_offer = offers[0] if isinstance(offers, list) else offers

        return {
            'title': data.get('name'),
            'description': data.get('description'),
            'price': self._parse_price(main_offer.get('price')),
            'currency': main_offer.get('priceCurrency'),
            'sku': data.get('sku'),
            'brand': self._parse_brand(data.get('brand')),
            'images': self._parse_images(data.get('image')),
            'variants': [],
            'rating': self._parse_aggregate_rating(data.get('aggregateRating'))
        }

    def _build_product(self, data: Dict) -> Product:
        """Ham veriyi Product nesnesine dönüştürür."""
        return Product(
            basic_info=BasicInfo(
                title=data.get('title'),
                description=data.get('description'),
                handle=data.get('handle'),
                vendor=data.get('vendor') or data.get('brand'),
                product_type=data.get('product_type'),
                sku=data.get('sku'),
                tags=[],
                updated_at=data.get('updated_at'),
                created_at=data.get('created_at'),
            ),
            pricing=Pricing(
                price=data.get('price', 0.0),
                compare_at_price=data.get('compare_at_price'),
                currency=data.get('currency', ''),
                taxable=data.get('taxable'),
                tax_code=data.get('tax_code')
            ),
            media=Media(
                images=data.get('images', []),
                videos=[],
                models_3d=[],
            ),
            rating=data.get('rating') or Rating(),
            variants=data.get('variants', []),
        )

    # YARDIMCI METOTLAR
    def _is_product_node(self, node: Dict) -> bool:
        """Verilen node'un Product tipinde olup olmadığını kontrol eder."""
        node_type = node.get('@type')
        if isinstance(node_type, list):
            return 'Product' in node_type
        return node_type == 'Product'

    def _parse_price(self, value: Union[str, float, None]) -> Optional[float]:
        """Fiyat değerini float'a çevirir (Avrupa formatını destekler)."""
        if value is None:
            return None
        try:
            if isinstance(value, str):
                value = value.replace(',', '.').strip()
            return float(value)
        except (ValueError, TypeError):
            return None

    def _parse_images(self, image_node: Union[str, List, Dict, None]) -> List[str]:
        """Image verisini standart URL listesine çevirir."""
        if isinstance(image_node, str):
            return [image_node]
        if isinstance(image_node, list):
            return [img.get('url') if isinstance(img, dict) else img for img in image_node]
        if isinstance(image_node, dict):
            return [image_node.get('url')] if 'url' in image_node else []
        return []

    def _parse_brand(self, brand_data: Union[str, Dict, None]) -> Optional[str]:
        """Marka bilgisini çıkarır."""
        if isinstance(brand_data, dict):
            return brand_data.get('name')
        return brand_data if isinstance(brand_data, str) else None

    def _parse_aggregate_rating(self, rating_data: Union[Dict, None]) -> Optional[Rating]:
        """Rating verisini parse eder."""
        if not isinstance(rating_data, dict):
            return None

        try:
            return Rating(
                average=float(rating_data.get('ratingValue', 0)),
                total_ratings=int(rating_data.get('reviewCount', 0)))
        except (ValueError, TypeError):
            return None

    def _find_graph_node(self, graph: List[Dict], node_ref: Union[Dict, str, None], default=None):
        """Graph içinde referans verilen node'u bulur."""
        if isinstance(node_ref, dict) and '@id' in node_ref:
            return next((node for node in graph if node.get('@id') == node_ref['@id']), default)
        return node_ref if node_ref else default

    def _parse_variants(self, graph: List[Dict], variants_ref: List) -> List[Dict]:
        """Varyantları parse eder."""
        variants = []
        for variant_ref in variants_ref:
            variant_node = self._find_graph_node(graph, variant_ref)
            if variant_node:
                variants.append(self._parse_variant(variant_node, graph))
        return variants

    def _parse_variant(self, variant_node: Dict, graph: List[Dict]) -> Dict:
        """Tek bir varyantı parse eder."""
        offer_node = self._find_graph_node(graph, variant_node.get('offers'), {})
        image_node = self._find_graph_node(graph, variant_node.get('image'))

        return {
            'sku': variant_node.get('sku'),
            'title': variant_node.get('name'),
            'price': self._parse_price(offer_node.get('price')),
            'currency': offer_node.get('priceCurrency'),
            'available': 'InStock' in offer_node.get('availability', ''),
            'image': self._parse_images(image_node)[0] if image_node else None
        }