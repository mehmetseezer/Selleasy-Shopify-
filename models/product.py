from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Variant:
    id: int = 0
    title: str = ""
    sku: str = ""
    price: float = 0.0
    compare_at_price: Optional[float] = None
    currency: str = ""
    available: bool = True
    inventory_quantity: int = 0
    image: Optional[str] = None
    weight: Optional[float] = None
    weight_unit: Optional[str] = None
    option1: Optional[str] = None
    option2: Optional[str] = None
    option3: Optional[str] = None
    barcode: Optional[str] = None
    requires_shipping: Optional[bool] = None

@dataclass
class Option:
    id: int = 0
    product_id: int = 0
    name: str = ""
    position: int = 0
    values: List[str] = field(default_factory=list)

@dataclass
class Media:
    images: List[str] = field(default_factory=list)
    videos: List[str] = field(default_factory=list)
    models_3d: List[str] = field(default_factory=list)

@dataclass
class Pricing:
    price: float = 0.0
    compare_at_price: Optional[float] = None
    currency: str = ""
    taxable: Optional[bool] = None
    tax_code: Optional[str] = None

@dataclass
class Inventory:
    stock_quantity: int = 0
    in_stock: bool = True
    inventory_management: Optional[str] = None
    inventory_policy: Optional[str] = None

@dataclass
class BasicInfo:
    title: str = ""
    description: str = ""
    sku: str = ""
    vendor: str = ""
    product_type: str = ""
    tags: List[str] = field(default_factory=list)
    handle: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

@dataclass
class SEO:
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    canonical_url: Optional[str] = None

@dataclass
class Reviewer:
    display_name: str = ''
    is_verified: bool = False

@dataclass
class Review:
    title: str = ''
    body: str = ''
    rating: int = 0
    reviewer: Reviewer = field(default_factory=Reviewer)
    date_created: str = ''

@dataclass
class Rating:
    average: float = 0.0
    total_ratings: int = 0

@dataclass
class Product:
    url: str = ""
    basic_info: BasicInfo = field(default_factory=BasicInfo)
    pricing: Pricing = field(default_factory=Pricing)
    inventory: Inventory = field(default_factory=Inventory)
    media: Media = field(default_factory=Media)
    variants: List[Variant] = field(default_factory=list)
    options: List[Option] = field(default_factory=list)
    seo: SEO = field(default_factory=SEO)
    rating: Rating = field(default_factory=Rating)
    reviews: List[Review] = field(default_factory=list)