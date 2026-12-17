from pathlib import Path

from pydantic import BaseModel, TypeAdapter

CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "catalog.json"

FieldValue = str | int | bool


class Variant(BaseModel):
    sku: str
    options: dict[str, FieldValue]
    mrp: int | None
    price: int
    stock: int


class Product(BaseModel):
    product_id: str
    title: str
    brand: str | None
    category_path: list[str | None]
    attributes: dict[str, FieldValue]
    variants: list[Variant]

    @property
    def category(self) -> str | None:
        return self.category_path[-1]


def load_catalog(path: Path = CATALOG_PATH) -> list[Product]:
    return TypeAdapter(list[Product]).validate_json(path.read_bytes())


def field_values(products: list[Product]) -> dict[str, list[FieldValue]]:
    values: dict[str, set[FieldValue]] = {"category": set(), "brand": set()}

    for product in products:
        if product.category:
            values["category"].add(product.category)
        if product.brand:
            values["brand"].add(product.brand)

        for name, value in product.attributes.items():
            if name not in values:
                values[name] = set()
            values[name].add(value)

        for variant in product.variants:
            for name, value in variant.options.items():
                if name not in values:
                    values[name] = set()
                values[name].add(value)

    result: dict[str, list[FieldValue]] = {}
    for name, found in values.items():
        result[name] = sorted(found)
    return result
