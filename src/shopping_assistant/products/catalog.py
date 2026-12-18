import re
from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from shopping_assistant.settings import PROJECT_ROOT

CATALOG_PATH = PROJECT_ROOT / "data" / "catalog.json"
FIELDS_READ_FROM_TITLE = ["color", "size", "material", "waist", "inseam"]
PREFIX_IN_TITLE = {"waist": "w", "inseam": "l"}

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
    products = TypeAdapter(list[Product]).validate_json(path.read_bytes())
    catalog_values = field_values(products)

    for product in products:
        if is_flat(product):
            fill_from_title(product, catalog_values)
    return products


def is_flat(product: Product) -> bool:
    return not product.attributes and len(product.variants) == 1 and not product.variants[0].options


def fill_from_title(product: Product, catalog_values: dict[str, list[FieldValue]]) -> None:
    words = re.findall(r"[a-z0-9]+", product.title.lower())
    title_words = " " + " ".join(words) + " "

    if product.category is None:
        categories = find_category(title_words, catalog_values["category"])
        if len(categories) == 1:
            product.category_path[-1] = categories[0]

    for field in FIELDS_READ_FROM_TITLE:
        found = find_in_title(title_words, catalog_values[field], PREFIX_IN_TITLE.get(field, ""))
        if len(found) != 1:
            continue
        if field == "material":
            product.attributes[field] = found[0]
        else:
            product.variants[0].options[field] = found[0]


def find_category(title_words: str, categories: list[FieldValue]) -> list[str]:
    found: list[str] = []
    for category in categories:
        name = str(category).lower()
        if f" {name} " in title_words or f" {singular(name)} " in title_words:
            found.append(str(category))
    return found


def find_in_title(title_words: str, values: list[FieldValue], prefix: str) -> list[FieldValue]:
    found: list[FieldValue] = []
    for value in sorted(values, key=length_as_text, reverse=True):
        word = f" {prefix}{str(value).lower()} "
        if word in title_words:
            found.append(value)
            title_words = title_words.replace(word, " ")
    return found


def length_as_text(value: FieldValue) -> int:
    return len(str(value))


def singular(name: str) -> str:
    if name.endswith("sses"):
        return name[:-2]
    if name.endswith("s"):
        return name[:-1]
    return name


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
