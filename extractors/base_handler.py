from abc import ABC, abstractmethod
from models.product import Product

class BaseHandler(ABC):
    def __init__(self, url: str):
        self.url = url

    def extract(self) -> Product:
        product = self._extract()
        if product:
            product.url = self.url
        return product

    @abstractmethod
    def _extract(self) -> Product:
        pass
