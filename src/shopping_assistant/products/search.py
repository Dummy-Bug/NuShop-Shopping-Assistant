from pydantic import BaseModel

from shopping_assistant.products.catalog import FieldValue, Product, Variant, field_values
from shopping_assistant.understanding.understanding import Constraint, Search


class ProductMatch(BaseModel):
    product: Product
    variants: list[Variant]


class SearchResult(BaseModel):
    constraints: list[Constraint]
    matches: list[ProductMatch]


def run_search(products: list[Product], search: Search) -> list[SearchResult]:
    results: list[SearchResult] = []
    for constraints in split_empty_field(products, search.constraints):
        results.append(find_matches(products, constraints, search.quantity))
    return results


def split_empty_field(products: list[Product], constraints: list[Constraint]) -> list[list[Constraint]]:
    for index in range(len(constraints)):
        empty = constraints[index]
        if empty.field is not None:
            continue

        constraint_lists: list[list[Constraint]] = []
        for field in fields_with_value(products_in_category(products, constraints), empty.values):
            filled = list(constraints)
            filled[index] = Constraint(field=field, operator=empty.operator, values=empty.values)
            constraint_lists.append(filled)

        if constraint_lists:
            return constraint_lists

    return [constraints]


def fields_with_value(products: list[Product], values: list[FieldValue]) -> list[str]:
    fields: list[str] = []
    for field, catalog_values in field_values(products).items():
        for value in values:
            if value in catalog_values:
                fields.append(field)
                break
    return fields


def products_in_category(products: list[Product], constraints: list[Constraint]) -> list[Product]:
    for constraint in constraints:
        if constraint.field != "category":
            continue

        in_category: list[Product] = []
        for product in products:
            if product.category in constraint.values:
                in_category.append(product)
        return in_category

    return products


def find_matches(products: list[Product], constraints: list[Constraint], quantity: int) -> SearchResult:
    without_average: list[Constraint] = []
    for constraint in constraints:
        if not asks_for_average(constraint):
            without_average.append(constraint)

    if len(without_average) < len(constraints):
        average = average_price(matching_products(products, without_average, quantity))
        with_number: list[Constraint] = []
        for constraint in constraints:
            with_number.append(replace_average(constraint, average))
        constraints = with_number

    matches = matching_products(products, constraints, quantity)
    matches.sort(key=cheapest_variant)
    return SearchResult(constraints=constraints, matches=matches)


def matching_products(products: list[Product], constraints: list[Constraint], quantity: int) -> list[ProductMatch]:
    matches: list[ProductMatch] = []
    for product in products:
        variants: list[Variant] = []
        for variant in product.variants:
            if variant.stock >= quantity and all_constraints_hold(product, variant, constraints):
                variants.append(variant)

        if variants:
            variants.sort(key=price_then_sku)
            matches.append(ProductMatch(product=product, variants=variants))
    return matches


def all_constraints_hold(product: Product, variant: Variant, constraints: list[Constraint]) -> bool:
    for constraint in constraints:
        if not constraint_holds(product, variant, constraint):
            return False
    return True


def constraint_holds(product: Product, variant: Variant, constraint: Constraint) -> bool:
    value = value_of(product, variant, constraint.field)
    if value is None:
        return False

    if constraint.operator == "in":
        return value in constraint.values
    if constraint.operator == "not_in":
        return value not in constraint.values

    limit = constraint.values[0]
    if not isinstance(value, int) or not isinstance(limit, int):
        return False
    if constraint.operator == "lte":
        return value <= limit
    return value >= limit


def value_of(product: Product, variant: Variant, field: str | None) -> FieldValue | None:
    if field is None:
        return None
    if field == "category":
        return product.category
    if field == "brand":
        return product.brand
    if field == "price":
        return variant.price
    if field in variant.options:
        return variant.options[field]
    if field in product.attributes:
        return product.attributes[field]
    return None


def asks_for_average(constraint: Constraint) -> bool:
    return constraint.values == ["average"]


def average_price(matches: list[ProductMatch]) -> int | None:
    prices: list[int] = []
    for match in matches:
        for variant in match.variants:
            prices.append(variant.price)

    if not prices:
        return None
    return round(sum(prices) / len(prices))


def replace_average(constraint: Constraint, average: int | None) -> Constraint:
    if not asks_for_average(constraint) or average is None:
        return constraint
    return Constraint(field=constraint.field, operator=constraint.operator, values=[average])


def price_then_sku(variant: Variant) -> tuple[int, str]:
    return variant.price, variant.sku


def cheapest_variant(match: ProductMatch) -> tuple[int, str]:
    return price_then_sku(match.variants[0])
