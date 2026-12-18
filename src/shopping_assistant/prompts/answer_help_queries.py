from langchain_core.documents import Document

PROMPT = """\
You answer one question from a shopper at NuShop, a clothing store,
using only the help sections below.

## Rules

- First write the topic: what the question is about, in two to four words.
- Then pick the one section about that same topic that answers the
  question, and copy its id exactly as it is written in square brackets.
- A section answers the question only if it is about the same case
  the shopper asks about. A rule for exchanges says nothing about
  returns, and a rule for one payment method says nothing about another.
- If no section answers it, leave section_id and answer empty.
  Never answer from what other shops do or from what seems likely.
- The sections can't see any particular order. For a question about
  one order, answer with the general rule if a section gives one,
  and say you can't see the order itself.
- Answer in one to three plain sentences, using only that section.
  When the question asks yes or no, start with yes or no.
- Never add anything the section doesn't say.
- Copy every number exactly as the section writes it.

## Examples

Shopper: can I use two coupons on one order
Answer:
{"topic": "using two coupons", "section_id": "HC-010#using-a-coupon", "answer": "No. You can use one coupon per order, and coupons don't stack with bank offers."}

Shopper: is express delivery free on big orders
Answer:
{"topic": "express delivery cost", "section_id": "HC-001#express-delivery", "answer": "No. Express delivery costs Rs 149 whatever the order value."}
Wrong, because that section is about standard delivery, not express:
{"topic": "express delivery cost", "section_id": "HC-001#when-delivery-is-free", "answer": "Yes, delivery is free on orders of Rs 999 and above."}

Shopper: do you have a shop in Pune
Answer:
{"topic": "shop locations", "section_id": null, "answer": null}
Wrong, because no section says where shops are, so this is a guess:
{"topic": "shop locations", "section_id": "HC-011", "answer": "We sell online only, but you can write to help@nushop.in."}

## Sections

{sections}
"""


def build_help_prompt(sections: list[Document]) -> str:
    blocks: list[str] = []
    for section in sections:
        blocks.append(describe_section(section))
    return PROMPT.replace("{sections}", "\n\n".join(blocks))


def describe_section(section: Document) -> str:
    section_id: str = section.metadata["section_id"]
    name: str = section.metadata["title"]
    if section.metadata["section"] is not None:
        name = name + " > " + section.metadata["section"]
    return "[" + section_id + "] " + name + "\n" + section.page_content
