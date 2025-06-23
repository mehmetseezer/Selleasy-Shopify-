# utils/logger.py

import logging
import sys

# Temel logging yapılandırması
logger = logging.getLogger("web_utils")
logger.setLevel(logging.DEBUG)  # Geliştirme için DEBUG, üretim için WARNING/ERROR

handler = logging.StreamHandler(sys.stdout)
formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] %(message)s")
handler.setFormatter(formatter)

# Aynı handler'ı birden fazla kez eklememek için kontrol
if not logger.handlers:
    logger.addHandler(handler)
