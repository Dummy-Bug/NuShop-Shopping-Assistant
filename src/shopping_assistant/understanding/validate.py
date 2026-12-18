from shopping_assistant.products.catalog import Product, field_values, singular
from shopping_assistant.understanding.schema import Constraint, Search


def fields_by_category(products: list[Product]) -> dict[str, list[str]]:
    fields_of_category: dict[str, list[str]] = {}
    for category in field_values(products)["category"]:
        in_category: list[Product] = []
        for product in products:
            if product.category == category:
                in_category.append(product)

        fields = list(field_values(in_category).keys())
        fields.append("price")
        fields_of_category[str(category)] = fields
    return fields_of_category


def clear_fields_not_named(search: Search, message: str) -> None:
    for constraint in search.constraints:
        if constraint.field is None or constraint.field == "price":
            continue
        if not constraint.values or not isinstance(constraint.values[0], int):
            continue
        if singular(constraint.field) not in message.lower():
            constraint.field = None


def find_mistakes(search: Search, fields_of_category: dict[str, list[str]]) -> list[str]:
    mistakes: list[str] = []
    categories = categories_named(search)

    if len(categories) > 1:
        mistakes.append("One search names " + " and ".join(categories) + ". Write one search per item.")

    for category in categories:
        if category not in fields_of_category:
            known = ", ".join(fields_of_category)
            mistakes.append(f"{category} is not a category. The categories are {known}.")

    for constraint in search.constraints:
        field_mistake = find_field_mistake(constraint, categories, fields_of_category)
        if field_mistake is not None:
            mistakes.append(field_mistake)

        value_mistake = find_value_mistake(constraint)
        if value_mistake is not None:
            mistakes.append(value_mistake)

    return mistakes


def categories_named(search: Search) -> list[str]:
    categories: list[str] = []
    for constraint in search.constraints:
        if constraint.field == "category" and constraint.operator == "in":
            for value in constraint.values:
                categories.append(str(value))
    return categories


def find_field_mistake(
    constraint: Constraint, categories: list[str], fields_of_category: dict[str, list[str]]
) -> str | None:
    field = constraint.field
    if field is None:
        return None

    if len(categories) == 1 and categories[0] in fields_of_category:
        category_fields = fields_of_category[categories[0]]
        if field not in category_fields:
            known = ", ".join(category_fields)
            return f"{categories[0]} have no field {field}. Their fields are {known}."
        return None

    for category_fields in fields_of_category.values():
        if field in category_fields:
            return None
    return f"No category has a field {field}."


def find_value_mistake(constraint: Constraint) -> str | None:
    is_limit = constraint.operator == "lte" or constraint.operator == "gte"

    if not is_limit:
        if "average" in constraint.values:
            return "average is allowed only with price lte or gte."
        return None

    if len(constraint.values) != 1:
        return f"{constraint.field} {constraint.operator} takes exactly one value."

    value = constraint.values[0]
    if value == "average":
        if constraint.field != "price":
            return "average is allowed only on price."
        return None

    if not isinstance(value, int):
        return f"{constraint.field} {constraint.operator} takes a number."
    return None
