from extractors.web_source.handlers.web_source_handler import WebSourceHandler
from models.product import Product, BasicInfo, Pricing, SEO, Review
from bs4 import BeautifulSoup
from extractors.web_source.handlers.reviews.review_chain import ReviewChain
from extractors.web_source.handlers.reviews.review_handlers.okendo import OkendoHandler
from extractors.web_source.handlers.reviews.review_handlers.judge_me import JudgeMeHandler
from extractors.web_source.handlers.reviews.review_handlers.yotpo import YotpoHandler
from extractors.web_source.handlers.reviews.review_handlers.klaviyo import KlaviyoHandler
from extractors.web_source.handlers.reviews.review_handlers.loox import LooxHandler
from extractors.web_source.handlers.reviews.review_handlers.stamped import StampedHandler
from extractors.web_source.handlers.reviews.review_handlers.kudos import KudosHandler
from extractors.web_source.handlers.reviews.review_handlers.vitals import VitalsHandler
from extractors.web_source.handlers.reviews.review_handlers.ryviu import RyviuHandler
class ReviewHandler(WebSourceHandler):
    def handle(self, soup: BeautifulSoup) -> Product:
        chain = self._build_chain()
        product = chain.handle(soup)
        return product

    def _build_chain(self) -> ReviewChain:
        chain = ReviewChain()
        chain.add_handler(OkendoHandler())
        chain.add_handler(YotpoHandler())
        chain.add_handler(JudgeMeHandler())
        chain.add_handler(KlaviyoHandler())
        chain.add_handler(LooxHandler())
        chain.add_handler(StampedHandler())
        chain.add_handler(VitalsHandler())
        chain.add_handler(KudosHandler())
        chain.add_handler(RyviuHandler())
        return chain