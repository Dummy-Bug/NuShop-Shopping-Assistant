from typing import Literal

from pydantic import BaseModel, Field

from shopping_assistant.products.catalog import FieldValue


class Constraint(BaseModel):
    field: str | None = Field(
        description="The catalog key this is about, such as color, size, price or occasion. "
        "null when the shopper gave a value without saying which key it belongs to."
    )
    operator: Literal["in", "not_in", "lte", "gte"] = Field(
        description="in: the product's value must be one of values. "
        "not_in: it must be none of values. "
        "lte: at most the number in values. gte: at least the number in values."
    )
    values: list[FieldValue] = Field(
        description="Values spelled the way the catalog spells them. "
        "For lte and gte, exactly one number, or the word average."
    )


class Search(BaseModel):
    constraints: list[Constraint] = Field(
        description="Everything the shopper said about this one item. Every constraint must hold."
    )
    refers_to_unseen_product: bool = Field(
        default=False,
        description="True when the shopper points at one particular product without describing it, "
        "such as this or it.",
    )
    quantity: int = Field(
        default=1,
        ge=1,
        description="How many of this item the shopper wants, when they say a number, such as two shirts.",
    )


class Understanding(BaseModel):
    route: Literal["product", "help", "neither"] = Field(
        description="product: the shopper wants to find or check clothes. "
        "help: a question about orders, delivery, returns, payments or the shop's policies. "
        "neither: anything else."
    )
    searches: list[Search] = Field(
        description="One search per item the shopper wants. Empty unless route is product."
    )
