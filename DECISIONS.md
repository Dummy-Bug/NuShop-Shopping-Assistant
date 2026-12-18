# Decisions

## Assumptions

1. **"this" means the product on the shopper's screen.** A real app would send it with the message; the CLI has no screen, so I ask the shopper to describe it, with the size.

2. **"two shirts" means two of the same shirt.** The brief doesn't say. If the shopper meant two different shirts, I hide some that would do, but never show one they can't buy.

## How it works

## Why each part is built the way it is

1. **LangGraph for the flow.** The model writes the understanding, code checks it, and `route` picks the next node. I'm familiar with it, and LangChain covers structured output and retrieval.

2. **Reading options from `variants`, not from `option_types`.** `option_types` lists values that no variant has. Product P-04230's `option_types` has color Navy and sizes XS to L, but its only Navy variant is an L, so "navy dress in S" would match a dress nobody can buy, which breaks the founder's first firm thing.

3. **Dropping `description` when loading.** Descriptions can't be trusted: 8 of them state a wrong price (P-04152's says Rs 700, its variants cost ₹1350), and some carry planted instructions (P-04131). Dropped at load, nothing later can show one or send it to the model.

4. **Asking the model again when a constraint fails the check.** Kurtas keep "embroidered" under `work`, dresses under `embellishment`. If the model writes `embellishment` for a kurta, code sends it back once with the keys kurtas have; if it's still wrong, I don't run that search, and the reply says which part I couldn't understand. A search with two categories is sent back too: "navy shirt and white trousers" merged into one search would also show white shirts.

5. **When the shopper doesn't say which key, code finds it in the catalog.** For "trousers in 32", both `waist` and `inseam` hold 32, so I search both and label each list; guessing waist could show trousers that don't fit.

6. **Results always come cheapest first, and SKU breaks a tie.** "cheapest trousers" then needs nothing from the model, and three trousers at ₹1350 always come in the same order.

7. **Flat products get their missing facts from the title, read by code.** Code finds the catalog's own colours, sizes, categories and materials anywhere in the title, and a waist written as W34.

8. **Code writes the reply, not the model.** Prices and stock are copied from the record, so nothing in the reply can be invented. The cost is one plain voice, in English only.

## Trade-offs

1. **For "affordable", the model writes the word `average`, not a number.** A tool could hand the model the average price, but it would be worked out before code checks the search, so before "in 32" is split into waist and inseam. Code works it out last, per search, at the cost of a word where values usually go, which the check allows only on `price`.

2. **A flat product is missed when its title uses a word no other product has.** 53 products have only a title, such as "Cotton Shirt - Beige - L", and code reads their colour and size from it using values other products already have. A shirt titled "Lavender" isn't found for "lavender shirt". A model would read it, but could also misread a title and show a wrong match.

3. **For a number, code trusts a field only when the message names it.** Gemini 2.5 Flash reads "trousers in 32" as waist even when told not to, so code empties the field and searches both waist and inseam. The cost: "kamar 32" also gets an extra inseam list, though the model read it right. Trusting the model instead would show waist-only trousers to a shopper who meant inseam 32.

## Where it breaks

1. **"Most expensive first" can't be asked for.** "your most premium shirts" still comes cheapest first.

## Next two weeks

1. **Discount filters, such as "at least 30% off".** No dev query asks for one, and it needs a rule for products whose `mrp` is missing or below the price.

2. **A model fallback for facts code can't read from a title.** Its answers are marked unconfirmed, so they're never shown as a full match.

## AI tool use

I designed the assistant and made every decision in this document, using Claude Code as my assistant: I had it check my options against the catalog, and write code to my decisions, which I reviewed file by file before keeping.

One thing I rejected: it recommended reading a bare "32" on trousers as the waist. A shopper with waist 34 and inseam 32 would then be shown trousers that don't fit, so I search both readings and label each.
