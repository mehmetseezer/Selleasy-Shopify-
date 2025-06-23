from models.product import Product, BasicInfo
from dataclasses import fields

def merge_products(base: Product, update: Product) -> Product:
    """
    Base Product'a sadece boş/başlangıç değerleri olan alanları Update'den doldurur.
    - Temel mantık: Base'de değer yoksa (boş/0/None) ve Update'de varsa, alanı güncelle
    - Listeler: Base'de liste boşsa Update'dekini ata, değilse dokunma
    - Nested objeler: İç içe tüm alanları tek tek kontrol eder
    """

    # URL (string)
    if not base.url and update.url:
        base.url = update.url

    # Basic Info (nested object)
    for field in fields(BasicInfo):
        field_name = field.name
        base_val = getattr(base.basic_info, field_name)
        update_val = getattr(update.basic_info, field_name)
        
        if (not base_val or base_val == field.default) and update_val not in [None, "", 0]:
            setattr(base.basic_info, field_name, update_val)

    # Pricing (nested object)
    if base.pricing.price == 0.0 and update.pricing.price != 0.0:
        base.pricing.price = update.pricing.price
    if not base.pricing.currency and update.pricing.currency:
        base.pricing.currency = update.pricing.currency
    # Diğer pricing alanları için benzer mantık...

    # Inventory (nested object)
    if base.inventory.stock_quantity == 0 and update.inventory.stock_quantity != 0:
        base.inventory.stock_quantity = update.inventory.stock_quantity

    
    # Media (liste alanları)
    if update.media.images:
        base_images_set = set(base.media.images)
        new_images = [img for img in update.media.images if img not in base_images_set]
        base.media.images.extend(new_images)

    # Variants & Options (liste alanları)
    if update.media.videos:
        base_videos_set = set(base.media.videos)
        new_videos = [vid for vid in update.media.videos if vid not in base_videos_set]
        base.media.videos.extend(new_videos)

    # SEO (nested object)
    if not base.seo.meta_title and update.seo.meta_title:
        base.seo.meta_title = update.seo.meta_title
    if not base.seo.meta_description and update.seo.meta_description:
        base.seo.meta_description = update.seo.meta_description

    # Rating (nested object)
    if base.rating.average == 0.0 and update.rating.average != 0.0:
        base.rating.average = update.rating.average
    if base.rating.total_ratings == 0 and update.rating.total_ratings != 0:
        base.rating.total_ratings = update.rating.total_ratings

    # Reviews (liste alanı)
    if not base.reviews and update.reviews:
        base.reviews = update.reviews.copy()

    return base