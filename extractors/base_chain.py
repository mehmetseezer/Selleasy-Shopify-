from models.product import Product  # Update with the actual location of your Product model
from utils.merge_product import merge_products
from typing import Optional, List
from extractors.base_handler import BaseHandler

class BaseChain:
    def __init__(self):
        self._handlers: List[BaseHandler] = []

    def add_handler(self, handler: BaseHandler):
        self._handlers.append(handler)

    def handle(self) -> Optional[Product]:
        merged_product: Optional[Product] = None
        for handler in self._handlers:
            result = handler.extract()
            if result:
                if merged_product is None:
                    merged_product = result
                else:
                    merged_product = merge_products(merged_product, result)
        return merged_product