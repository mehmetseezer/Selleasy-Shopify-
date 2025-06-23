import re
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from utils.fetcher import get_json
from models.product import Product, BasicInfo, Pricing, Inventory, Media, Variant, Option
from extractors.base_handler import BaseHandler

class APIHandler(BaseHandler):
    def _extract(self) -> Product | None:
        print('API handler çalıştı')

        parsed_url = urlparse(self.url)
        match = re.search(r'/products/([^/?]+)', parsed_url.path)
        if not match:
            return self._empty_product()

        product_handle = match.group(1)
        api_url = f"{parsed_url.scheme}://{parsed_url.netloc}/products/{product_handle}.json"

        try:
            data = get_json(api_url).get("product")
            if not data:
                return self._empty_product()

            image_map = {
                img.get('id'): img.get('src') for img in data.get('images', [])
            }

            variants = []
            for v in data.get('variants', []):
                image_url = image_map.get(v.get('image_id'))
                variants.append(Variant(
                    id=v.get('id'),
                    title=v.get('title', ''),
                    sku=v.get('sku', ''),
                    price=float(v.get('price', 0.0)),
                    compare_at_price=float(v.get('compare_at_price')) if v.get('compare_at_price') else None,
                    currency=v.get('price_currency', ''),
                    available=v.get('available', True),
                    inventory_quantity=v.get('inventory_quantity', 0),
                    image=image_url
                ))

            first_variant = variants[0] if variants else Variant()
            product = Product(
                url=self.url,
                basic_info=BasicInfo(
                    title=data.get('title', ''),
                    description=BeautifulSoup(data.get('body_html', ''), 'html.parser').get_text('\n', strip=True),
                    sku=first_variant.sku,
                    vendor=data.get('vendor'),
                    product_type=data.get('product_type', ''),
                    tags=[tag.strip() for tag in data.get('tags', '').split(',')] if data.get('tags') else [],
                    handle=data.get('handle', '')
                ),
                pricing=Pricing(
                    price=first_variant.price,
                    compare_at_price=first_variant.compare_at_price,
                    currency=first_variant.currency
                ),
                inventory=Inventory(
                    stock_quantity=first_variant.inventory_quantity,
                    in_stock=first_variant.available
                ),
                media=Media(
                    images=[img_url for img_url in image_map.values()]
                ),
                variants=variants,
                options=[
                    Option(
                        id=0,
                        product_id=data.get('id', 0),
                        name=opt.get('name', ''),
                        position=opt.get('position', 0),
                        values=opt.get('values', [])
                    ) for opt in data.get('options', [])
                ]
            )
            return product
        except Exception as e:
            return self._empty_product()

    def _empty_product(self) -> Product:
        return Product(
            url=self.url,
            basic_info=BasicInfo(
                title="",
                description="",
                sku="",
                vendor="",
                product_type="",
                tags=[],
                handle=""
            ),
            pricing=Pricing(
                price=0.0,
                compare_at_price=None,
                currency=""
            ),
            inventory=Inventory(
                stock_quantity=0,
                in_stock=False
            ),
            media=Media(
                images=[]
            ),
            variants=[],
            options=[]
        )
