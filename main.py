import json
import traceback

from extractors.web_source.web_handler import WebHandler
from extractors.api.api_handler import APIHandler
from extractors.selenium.selenium_handler import SeleniumHandler
from extractors.base_chain import BaseChain
from models.product import Product, Review

def process_url(url: str) -> Product | None:
    chain = BaseChain()
    chain.add_handler(WebHandler(url))
    chain.add_handler(APIHandler(url))
    chain.add_handler(SeleniumHandler(url))
    return chain.handle()

def main():
    input_file = "single_products_test.txt"
    output_file = "output_test.json"
    failed_urls_file = "failed_urls_test.txt"
    stats_file = "istatistikler_test.json"

    with open(input_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    results = []
    failed_urls = []

    stats = {
        "total_urls": len(urls),
        "successful": 0,
        "failed": 0,
        "title_found": 0,
        "vendor_found": 0,
        "product_type_found": 0,
        "sku_found": 0,
        "tags_found": 0,
        "description_found": 0,
        "price_found": 0,
        "currency_found": 0,
        "compare_at_price_found": 0,
        "stock_quantity_found": 0,
        "in_stock_found": 0,
        "variants_found": 0,
        "variant_count": 0,
        "images_found": 0,
        "image_count": 0,
        "meta_title_found": 0,
        "meta_description_found": 0,
        "rating_found": 0,
        "average_rating_found": 0,
        "total_ratings_found": 0,
        "reviews_found": 0,
        "review_count": 0,
    }

    for url in urls:
        print(f"Processing: {url}")
        try:
            product: Product | None = process_url(url)
            if product:
                result = {
                    "url": product.url,
                    "title": product.basic_info.title,
                    "vendor": product.basic_info.vendor,
                    "product_type": product.basic_info.product_type,
                    "sku": product.basic_info.sku,
                    "tags": product.basic_info.tags,
                    "description": product.basic_info.description,
                    "price": product.pricing.price,
                    "currency": product.pricing.currency,
                    "compare_at_price": product.pricing.compare_at_price,
                    "stock_quantity": product.inventory.stock_quantity,
                    "in_stock": product.inventory.in_stock,
                    "variants": [{
                        "id": v.id,
                        "title": v.title,
                        "price": v.price,
                        "inventory_quantity": v.inventory_quantity,
                        "sku": v.sku
                    } for v in product.variants] if product.variants else [],
                    "images": [{
                        "url": img,
                    } for img in product.media.images if isinstance(img, str)] if product.media.images else [],
                    "seo": {
                        "meta_title": product.seo.meta_title,
                        "meta_description": product.seo.meta_description
                    },
                    "rating": {
                        "average": product.rating.average if product.rating and product.rating.average is not None else 0.0 ,
                        "total_ratings": product.rating.total_ratings if product.rating and product.rating.total_ratings is not None else 0,
                    },
                    "reviews": [{
                        "title": review.title,
                        "body": review.body,
                        "rating": review.rating,
                        "date_created": review.date_created,
                        "reviewer": review.reviewer.display_name
                    } for review in product.reviews if isinstance(review, Review)] if product.reviews else [],
                }
                results.append(result)
                stats["successful"] += 1

                # Basic Info
                if product.basic_info.title:
                    stats["title_found"] += 1
                if product.basic_info.vendor:
                    stats["vendor_found"] += 1
                if product.basic_info.product_type:
                    stats["product_type_found"] += 1
                if product.basic_info.sku:
                    stats["sku_found"] += 1
                if product.basic_info.tags:
                    stats["tags_found"] += 1
                if product.basic_info.description:
                    stats["description_found"] += 1

                # Pricing
                if product.pricing.price is not None:
                    stats["price_found"] += 1
                if product.pricing.currency:
                    stats["currency_found"] += 1
                if product.pricing.compare_at_price is not None:
                    stats["compare_at_price_found"] += 1

                # Inventory
                if product.inventory.stock_quantity is not None:
                    stats["stock_quantity_found"] += 1
                if product.inventory.in_stock is not None:
                    stats["in_stock_found"] += 1

                # Variants
                if product.variants:
                    stats["variants_found"] += 1
                    stats["variant_count"] += len(product.variants)

                # Media
                if product.media.images:
                    stats["images_found"] += 1
                    stats["image_count"] += len(product.media.images)

                # SEO
                if product.seo.meta_title:
                    stats["meta_title_found"] += 1
                if product.seo.meta_description:
                    stats["meta_description_found"] += 1

                # Rating
                if product.rating:
                    stats["rating_found"] += 1
                if product.rating is not None and product.rating.average is not None and product.rating.average != 0.0:
                    stats["average_rating_found"] += 1
                if product.rating is not None and product.rating.total_ratings is not None and product.rating.total_ratings != 0:
                    stats["total_ratings_found"] += 1

                # Reviews
                if product.reviews:
                    stats["reviews_found"] += 1
                    stats["review_count"] += len(product.reviews)

            else:
                failed_urls.append(url)
                stats["failed"] += 1
        except Exception as e:
            print(f"Hata oluştu: {e}")
            traceback.print_exc()
            failed_urls.append(url)
            stats["failed"] += 1

    # JSON çıktısı
    with open(output_file, "w", encoding="utf-8") as f_out:
        json.dump(results, f_out, ensure_ascii=False, indent=2)

    # Başarısız URL'ler
    with open(failed_urls_file, "w", encoding="utf-8") as f_failed:
        for u in failed_urls:
            f_failed.write(u + "\n")

    # İstatistik hesaplama
    if stats["successful"] > 0:
        success_count = stats["successful"]
        stats["ratios"] = {
            "title_ratio": f"{(stats['title_found'] / success_count * 100):.2f}%",
            "vendor_ratio": f"{(stats['vendor_found'] / success_count * 100):.2f}%",
            "product_type_ratio": f"{(stats['product_type_found'] / success_count * 100):.2f}%",
            "sku_ratio": f"{(stats['sku_found'] / success_count * 100):.2f}%",
            "tags_ratio": f"{(stats['tags_found'] / success_count * 100):.2f}%",
            "description_ratio": f"{(stats['description_found'] / success_count * 100):.2f}%",
            "price_ratio": f"{(stats['price_found'] / success_count * 100):.2f}%",
            "currency_ratio": f"{(stats['currency_found'] / success_count * 100):.2f}%",
            "compare_at_price_ratio": f"{(stats['compare_at_price_found'] / success_count * 100):.2f}%",
            "stock_quantity_ratio": f"{(stats['stock_quantity_found'] / success_count * 100):.2f}%",
            "in_stock_ratio": f"{(stats['in_stock_found'] / success_count * 100):.2f}%",
            "variants_ratio": f"{(stats['variants_found'] / success_count * 100):.2f}%",
            "avg_variants_per_product": f"{(stats['variant_count'] / success_count):.2f}" if stats['variants_found'] > 0 else "0",
            "images_ratio": f"{(stats['images_found'] / success_count * 100):.2f}%",
            "avg_images_per_product": f"{(stats['image_count'] / success_count):.2f}" if stats['images_found'] > 0 else "0",
            "meta_title_ratio": f"{(stats['meta_title_found'] / success_count * 100):.2f}%",
            "meta_description_ratio": f"{(stats['meta_description_found'] / success_count * 100):.2f}%",
            "rating_ratio": f"{(stats['rating_found'] / success_count * 100):.2f}%",
            "average_rating_ratio": f"{(stats['average_rating_found'] / success_count * 100):.2f}%",
            "total_ratings_ratio": f"{(stats['total_ratings_found'] / success_count * 100):.2f}%",
            "reviews_ratio": f"{(stats['reviews_found'] / success_count * 100):.2f}%",
            "avg_reviews_per_product": f"{(stats['review_count'] / success_count):.2f}" if stats['reviews_found'] > 0 else "0",
        }
    else:
        stats["ratios"] = "No successful extractions to calculate ratios"

    with open(stats_file, "w", encoding="utf-8") as f_stats:
        json.dump(stats, f_stats, ensure_ascii=False, indent=2)

    print("\nİşlem tamamlandı...")

if __name__ == "__main__":
    main()
