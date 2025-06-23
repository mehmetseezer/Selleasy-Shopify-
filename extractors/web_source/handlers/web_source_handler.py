from abc import ABC, abstractmethod
from bs4 import BeautifulSoup
from typing import Optional
from models.product import Product
class WebSourceHandler(ABC):
    def __init__(self):
        self.next_handler: Optional['WebSourceHandler'] = None
    
    def set_next(self, handler: 'WebSourceHandler') -> 'WebSourceHandler':
        self.next_handler = handler
        return handler
    
    @abstractmethod
    def handle(self, soup: BeautifulSoup) -> Product:
        pass