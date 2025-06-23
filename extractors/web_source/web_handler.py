from extractors.base_handler import BaseHandler
from models.product import Product
from extractors.web_source.web_chain import WebChain
from extractors.web_source.handlers.ldjson_handler import LdJsonHandler
from extractors.web_source.handlers.meta_handler import MetaHandler
from extractors.web_source.handlers.reviews.review_handler import ReviewHandler
from utils.fetcher import get_soup

class WebHandler(BaseHandler):
    def _extract(self) -> Product:
        if not self.url:
            return None

        soup = get_soup(self.url)
        if not soup:
            return None

        chain = self._build_chain()
        product = chain.handle(soup)
        return product

    def _build_chain(self) -> WebChain:
        chain = WebChain()
        chain.add_handler(LdJsonHandler())
        chain.add_handler(ReviewHandler())
        chain.add_handler(MetaHandler())
        return chain