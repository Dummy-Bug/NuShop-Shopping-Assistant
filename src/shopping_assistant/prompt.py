from shopping_assistant.catalog import Product, field_values

PROMPT = """\
You read one message from a shopper at NuShop, a clothing store,
and write down what they asked for.

Rules:
- Write only what the shopper said. Never add a constraint they didn't ask for.
- Use only the keys and values listed below, spelled exactly as listed.
- Write one search per item the shopper wants.
- Name the item's category as category in, with one of the categories below.
  Leave it out if the shopper didn't say.
- If the shopper gives a value without saying which key it belongs to,
  such as "in 36", leave field empty.
- Prices are in rupees: "under 2k" is price lte 2000.

Keys and values, by category:

{categories}

Every category also has:
- price: the selling price in rupees. Use lte or gte with one number,
  or the word **average** when the shopper compares with usual prices.
  For example, "an affordable kurta" is price lte average,
  and "a premium dress" is price gte average.
"""


def build_prompt(products: list[Product]) -> str:
    categories: list[str] = []
    for product in products:
        if product.category and product.category not in categories:
            categories.append(product.category)
    categories.sort()

    blocks: list[str] = []
    for category in categories:
        in_category = [product for product in products if product.category == category]
        lines = [category]
        for name, values in field_values(in_category).items():
            if name == "category":
                continue
            lines.append(f"- {name}: {', '.join(str(value) for value in values)}")
        blocks.append("\n".join(lines))

    return PROMPT.format(categories="\n\n".join(blocks))
