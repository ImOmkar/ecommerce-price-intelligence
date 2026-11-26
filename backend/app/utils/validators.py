# import math


# class SearchRequestValidator:

#     REQUIRED_FIELDS = ["model"]

#     @staticmethod
#     def validate(data):
#         errors = {}

#         if not isinstance(data, dict):
#             return {"request": "Request body must be a JSON object."}

#         model = data.get("model")

#         if not isinstance(model, str) or not model.strip():
#             errors["model"] = "Smartphone model is required."

#         storage = data.get("storage_gb")
#         if storage is not None:
#             if isinstance(storage, bool) or not isinstance(storage, int):
#                 errors["storage_gb"] = "Storage must be an integer."
#             elif storage <= 0:
#                 errors["storage_gb"] = "Storage must be greater than zero."

#         colour = data.get("colour")
#         if colour is not None and not isinstance(colour, str):
#             errors["colour"] = "Colour must be a string."

#         budget = data.get("budget")

#         if budget is not None:
#             if isinstance(budget, bool) or not isinstance(budget, (int, float)):
#                 errors["budget"] = "Budget must be a number."
#             elif not math.isfinite(budget):
#                 errors["budget"] = "Budget must be a finite number."
#             elif budget <= 0:
#                 errors["budget"] = "Budget must be greater than zero."

#         return errors


import math


class SearchRequestValidator:

    REQUIRED_FIELDS = ["model"]

    @staticmethod
    def validate(data):
        errors = {}

        if not isinstance(data, dict):
            return {"request": "Request body must be a JSON object."}

        model = data.get("model")

        if not isinstance(model, str) or not model.strip():
            errors["model"] = "Smartphone model is required."

        storage = data.get("storage_gb")
        if storage is not None:
            if isinstance(storage, bool) or not isinstance(storage, int):
                errors["storage_gb"] = "Storage must be an integer."
            elif storage <= 0:
                errors["storage_gb"] = "Storage must be greater than zero."

        colour = data.get("colour")
        if colour is not None and not isinstance(colour, str):
            errors["colour"] = "Colour must be a string."

        for field in ("budget", "down_payment"):
            value = data.get(field)

            if value is None:
                continue

            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors[field] = f"{field.replace('_', ' ').capitalize()} must be a number."
            elif not math.isfinite(value):
                errors[field] = f"{field.replace('_', ' ').capitalize()} must be a finite number."
            elif field == "budget" and value <= 0:
                errors[field] = "Budget must be greater than zero."
            elif field == "down_payment" and value < 0:
                errors[field] = "Down payment cannot be negative."

        return errors
