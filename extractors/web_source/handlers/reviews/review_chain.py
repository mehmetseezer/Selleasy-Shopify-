from extractors.web_source.handlers.reviews.review_handlers.review_source_handler import ReviewSourceHandler
from models.product import Product
from bs4 import BeautifulSoup
from utils.merge_product import merge_products
from typing import Optional


class ReviewChain:
    def __init__(self):
        self._head_handler: Optional[ReviewSourceHandler] = None
        self._tail_handler: Optional[ReviewSourceHandler] = None

    def add_handler(self, handler: ReviewSourceHandler):
        if not self._head_handler:
            self._head_handler = handler
            self._tail_handler = handler
        else:
            self._tail_handler.set_next(handler)
            self._tail_handler = handler

    def handle(self, soup: BeautifulSoup) -> Product:
        current_handler = self._head_handler

        # Empty/default product
        merged_product: Optional[Product] = None

        while current_handler:
            result = current_handler.handle(soup)
            if result:
                if merged_product is None:
                    merged_product = result
                else:
                    merged_product = merge_products(merged_product, result)
            current_handler = current_handler.next_handler

        return merged_product