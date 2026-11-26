from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional



@dataclass
class ScrapedOffer:
    offer_type: str
    offer_text: str

    bank: Optional[str] = None

    discount_amount: Optional[float] = None
    discount_percentage: Optional[float] = None

    min_transaction_amount: Optional[float] = None
    max_discount: Optional[float] = None

    emi_available: bool = False
        
    emi_tenure_months: Optional[int] = None
    emi_interest_rate: Optional[float] = None

    terms: Optional[str] = None
    source_url: Optional[str] = None


@dataclass
class ScrapedProduct:
    product_name: str
    product_url: str
    source: str
    
    retailer_product_id: Optional[str] = None

    brand: Optional[str] = None
    model: Optional[str] = None
    storage_gb: Optional[int] = None
    colour: Optional[str] = None
    model_number: Optional[str] = None

    image_url: Optional[str] = None
    seller: Optional[str] = None

    currency: str = "INR"
    mrp: Optional[float] = None
    selling_price: Optional[float] = None
    
    emi_available: bool = False
    
    emi_comparison: Optional[dict] = None
    
    comparison: Optional[dict] = None
    
    offers: list[ScrapedOffer] = field(default_factory=list)

    availability: str = "unknown"
    rating: Optional[float] = None
    review_count: Optional[int] = None

    scraped_at: datetime = None
    
    
    # Database references populated after successful persistence.
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    listing_id: Optional[int] = None
    price_record_id: Optional[int] = None

    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.now(timezone.utc)
