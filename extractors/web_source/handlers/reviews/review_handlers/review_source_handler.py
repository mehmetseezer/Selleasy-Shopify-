from abc import ABC, abstractmethod
from bs4 import BeautifulSoup
from typing import Optional
from models.product import Product
class ReviewSourceHandler(ABC):
    def __init__(self):
        self.next_handler: Optional['ReviewSourceHandler'] = None
    
    def set_next(self, handler: 'ReviewSourceHandler') -> 'ReviewSourceHandler':
        self.next_handler = handler
        return handler
    
    @abstractmethod
    def handle(self, soup: BeautifulSoup) -> Product:
        pass