from models.product import Product  # Product modelinizin tanımlı olduğu yere göre güncelleyin
from extractors.base_handler import BaseHandler

class SeleniumHandler(BaseHandler):
    def _extract(self) -> Product | None:
        print('Selenium handler çalıştı')
        return Product()