# from dataclasses import asdict, is_dataclass
# from datetime import date, datetime

# from flask import Blueprint, current_app, jsonify, request

# from app.services.search_service import SearchService
# from app.utils.validators import SearchRequestValidator
# from app.scrapers.registry import SCRAPER_REGISTRY

# search_bp = Blueprint("search", __name__, url_prefix="/api")


# def serialize_product(product):
#     """Convert a ScrapedProduct dataclass into JSON-safe data."""
#     if not is_dataclass(product):
#         raise TypeError("Expected a ScrapedProduct dataclass.")

#     data = asdict(product)

#     for key, value in data.items():
#         if isinstance(value, (datetime, date)):
#             data[key] = value.isoformat()

#     return data


# @search_bp.route("/search", methods=["POST"])
# def search_products():
#     data = request.get_json(silent=True)

#     errors = SearchRequestValidator.validate(data)

#     if errors:
#         return jsonify({
#             "success": False,
#             "errors": errors
#         }), 400

#     # service = SearchService(SCRAPER_REGISTRY)
    
#     service = SearchService(
#         SCRAPER_REGISTRY,
#         emi_default_interest_rate=current_app.config.get(
#             "EMI_DEFAULT_ANNUAL_INTEREST_RATE", 15
#         ),
#         emi_default_tenures=current_app.config.get(
#             "EMI_DEFAULT_TENURES", (3, 6, 9, 12, 18, 24)
#         ),
#     )

#     result = service.search_products(
#         model=data["model"].strip(),
#         storage_gb=data.get("storage_gb"),
#         colour=data.get("colour"),
#         budget=data.get("budget"),
#     )

#     # Convert dataclass instances before passing them to jsonify.
#     result["results"] = [
#         serialize_product(product)
#         for product in result["results"]
#     ]

#     return jsonify({
#         "success": True,
#         "data": result
#     }), 200




from dataclasses import asdict, is_dataclass
from datetime import date, datetime

from flask import Blueprint, current_app, jsonify, request

from app.services.database_search_service import DatabaseSearchService
from app.utils.validators import SearchRequestValidator


search_bp = Blueprint("search", __name__, url_prefix="/api")


def serialize_product(product):
    """Convert a ScrapedProduct dataclass into JSON-safe data."""
    if not is_dataclass(product):
        raise TypeError("Expected a ScrapedProduct dataclass.")

    data = asdict(product)

    for key, value in data.items():
        if isinstance(value, (datetime, date)):
            data[key] = value.isoformat()

    return data


@search_bp.route("/search", methods=["POST"])
def search_products():
    data = request.get_json(silent=True)

    errors = SearchRequestValidator.validate(data)

    if errors:
        return jsonify({
            "success": False,
            "errors": errors,
        }), 400

    service = DatabaseSearchService(
        emi_default_interest_rate=current_app.config.get(
            "EMI_DEFAULT_ANNUAL_INTEREST_RATE", 15
        ),
        emi_default_tenures=current_app.config.get(
            "EMI_DEFAULT_TENURES", (3, 6, 9, 12, 18, 24)
        ),
    )

    result = service.search_products(
        model=data["model"].strip(),
        storage_gb=data.get("storage_gb"),
        colour=data.get("colour"),
        budget=data.get("budget"),
        down_payment=data.get("down_payment"),
    )

    result["results"] = [
        serialize_product(product)
        for product in result["results"]
    ]

    return jsonify({
        "success": True,
        "data": result,
    }), 200
