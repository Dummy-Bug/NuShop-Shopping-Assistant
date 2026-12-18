from shopping_assistant.products.catalog import FieldValue, Product, field_values

PROMPT = """\
You read one message from a shopper at NuShop, a clothing store,
and write down what they asked for.

## Rules

- Write only what the shopper said. Never add a constraint they didn't ask for.
- Use only the keys listed below for the item's category.
- Spell values the way they are listed. If the shopper's word isn't listed,
  write every listed value it covers.
  Never do this for a size or measurement: write it exactly as the shopper said.
- Write one search per item the shopper wants.
- Name the item's category as category in, with one of the categories below.
  Leave it out if the shopper didn't say.
- If the shopper gives a value without saying which key it belongs to,
  such as "in 36", leave field empty, even when one key seems likely.
  Code tries every key that holds the value.
- Words about order, such as cheapest, add no constraint:
  results always come cheapest first.
- Prices are in rupees: "under 2k" is price lte 2000.

## Keys and values, by category

{categories}

Every category also has:
- price: the selling price in rupees. Use lte or gte with one number,
  or the word **average** when the shopper compares with usual prices.

## Examples

Shopper: two affordable dresses
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Dresses"]},
        {"field": "price", "operator": "lte", "values": ["average"]}
      ],
      "quantity": 2
    }
  ]
}
Wrong, because the category is missing, so cheap shirts would be shown too:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "price", "operator": "lte", "values": ["average"]}
      ],
      "quantity": 2
    }
  ]
}

Shopper: a premium olive shirt and beige trousers
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Shirts"]},
        {"field": "color", "operator": "in", "values": ["Olive"]},
        {"field": "price", "operator": "gte", "values": ["average"]}
      ]
    },
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Trousers"]},
        {"field": "color", "operator": "in", "values": ["Beige"]}
      ]
    }
  ]
}
Wrong: adding price gte average to the trousers search too,
because "premium" was said about the shirt only.

Shopper: a printed kurta
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Kurtas"]},
        {"field": "work", "operator": "in", "values": ["printed"]}
      ]
    }
  ]
}
Wrong, because pattern is a key of Shirts, and Kurtas keep printed under work:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Kurtas"]},
        {"field": "pattern", "operator": "in", "values": ["printed"]}
      ]
    }
  ]
}

Shopper: trousers in 36
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Trousers"]},
        {"field": null, "operator": "in", "values": [36]}
      ]
    }
  ]
}
Wrong, because the shopper didn't say waist:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Trousers"]},
        {"field": "waist", "operator": "in", "values": [36]}
      ]
    }
  ]
}

Shopper: the cheapest dark red kurta
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Kurtas"]},
        {"field": "color", "operator": "in", "values": ["Maroon"]}
      ]
    }
  ]
}
Wrong, because cheapest is the order results come in, not a price limit:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Kurtas"]},
        {"field": "color", "operator": "in", "values": ["Maroon"]},
        {"field": "price", "operator": "lte", "values": ["average"]}
      ]
    }
  ]
}

Shopper: trousers with a 31 waist
Answer:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Trousers"]},
        {"field": "waist", "operator": "in", "values": [31]}
      ]
    }
  ]
}
Wrong, because trousers with waist 30 or 32 would not fit:
{
  "route": "product",
  "searches": [
    {
      "constraints": [
        {"field": "category", "operator": "in", "values": ["Trousers"]},
        {"field": "waist", "operator": "in", "values": [30, 32]}
      ]
    }
  ]
}

Shopper: can I cancel my order?
Answer:
{"route": "help", "searches": []}

Shopper: tell me a joke
Answer:
{"route": "neither", "searches": []}
"""


def build_prompt(products: list[Product]) -> str:
    categories: list[str] = []
    for product in products:
        if product.category and product.category not in categories:
            categories.append(product.category)
    categories.sort()

    blocks: list[str] = []
    for category in categories:
        in_category: list[Product] = []
        for product in products:
            if product.category == category:
                in_category.append(product)

        lines = [category]
        for name, values in field_values(in_category).items():
            if name == "category":
                continue
            lines.append(f"- {name}: {describe_values(name, values)}")
        blocks.append("\n".join(lines))

    return PROMPT.replace("{categories}", "\n\n".join(blocks))


def describe_values(name: str, values: list[FieldValue]) -> str:
    if name == "size":
        return "a letter size, such as M"
    if all_true_or_false(values):
        return "true or false"
    if all_numbers(values):
        return "a number"
    return ", ".join(str(value) for value in values)


def all_true_or_false(values: list[FieldValue]) -> bool:
    for value in values:
        if not isinstance(value, bool):
            return False
    return True


def all_numbers(values: list[FieldValue]) -> bool:
    for value in values:
        if not isinstance(value, int):
            return False
    return True
