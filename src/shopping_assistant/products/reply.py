from shopping_assistant.products.catalog import FieldValue, Product, Variant, singular
from shopping_assistant.products.search import ProductMatch, SearchResult, run_search
from shopping_assistant.settings import Config
from shopping_assistant.understanding.understanding import Constraint, Search, Understanding

WHAT_I_CAN_DO = "I can help you find clothes from NuShop, or answer questions about orders, delivery, returns and payments."
ASK_WHICH_PRODUCT = "Which product do you mean? Describe it, such as a navy linen shirt, with the size you want."
HELP_NOT_READY = "I can't answer questions about orders and policies yet."
NOT_UNDERSTOOD = "I couldn't understand this part of your message, so I didn't search for it:"


def write_reply(understanding: Understanding, not_understood: list[Search], products: list[Product], config: Config) -> str:
    if understanding.route == "help":
        return HELP_NOT_READY
    if understanding.route == "neither" or not understanding.searches:
        return WHAT_I_CAN_DO

    blocks: list[str] = []
    for search in understanding.searches:
        if search in not_understood:
            blocks.append(NOT_UNDERSTOOD + "\n" + describe_constraints(search.constraints, search.quantity))
            continue
        if search.refers_to_unseen_product:
            blocks.append(ASK_WHICH_PRODUCT)
            continue

        results = run_search(products, search)
        show_constraints = config.show_reasoning or len(results) > 1
        for result in results:
            blocks.append(describe_result(result, search.quantity, config.max_results, show_constraints))

    return "\n\n".join(blocks)


def describe_result(result: SearchResult, quantity: int, max_results: int, show_constraints: bool) -> str:
    lines: list[str] = []
    if show_constraints:
        lines.append("Understood as: " + describe_constraints(result.constraints, quantity))

    if not result.matches:
        lines.append(f"No {item_name(result.constraints)} I can confirm matches all of these.")
        return "\n".join(lines)

    shown = result.matches[:max_results]
    lines.append(f"Showing {len(shown)} of {len(result.matches)} that match:")
    number = 1
    for match in shown:
        lines.append(describe_match(number, match))
        number += 1
    return "\n".join(lines)


def describe_match(number: int, match: ProductMatch) -> str:
    lines = [f"{number}. {match.product.product_id} · {match.product.title}"]
    for variant in match.variants:
        lines.append("   " + describe_variant(variant))
    return "\n".join(lines)


def describe_variant(variant: Variant) -> str:
    details: list[str] = []
    for field, value in variant.options.items():
        if isinstance(value, int):
            details.append(f"{field} {value}")
        else:
            details.append(str(value))
    details.append(f"₹{variant.price}")
    details.append(f"{variant.stock} in stock")
    return " · ".join(details)


def describe_constraints(constraints: list[Constraint], quantity: int) -> str:
    descriptions: list[str] = []
    for constraint in constraints:
        descriptions.append(describe_constraint(constraint))

    if quantity > 1:
        descriptions.append(f"at least {quantity} in stock")
    else:
        descriptions.append("in stock")
    return " · ".join(descriptions)


def describe_constraint(constraint: Constraint) -> str:
    field = constraint.field
    if field is None:
        field = "unknown field"

    if constraint.operator == "in":
        return f"{field} is {join_values(constraint.values)}"
    if constraint.operator == "not_in":
        return f"{field} is not {join_values(constraint.values)}"

    limit = join_values(constraint.values)
    if field == "price":
        limit = "₹" + limit
    if constraint.operator == "lte":
        return f"{field} at most {limit}"
    return f"{field} at least {limit}"


def join_values(values: list[FieldValue]) -> str:
    words: list[str] = []
    for value in values:
        words.append(str(value))
    return " or ".join(words)


def item_name(constraints: list[Constraint]) -> str:
    for constraint in constraints:
        if constraint.field == "category" and constraint.operator == "in" and len(constraint.values) == 1:
            return singular(str(constraint.values[0])).lower()
    return "product"
