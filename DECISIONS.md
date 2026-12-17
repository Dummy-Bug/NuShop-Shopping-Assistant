# Decisions

## Assumptions

1. **A discount is the gap between `mrp` and `price`, as a share of `mrp`.** The brief doesn't define it. Where `mrp` is missing, or below the price, the discount is unknown.

2. **"this" means the product on the shopper's screen.** A real app would send it with the message; the CLI has no screen, so I ask the shopper to describe it, with the size.

## How it works

## Why each part is built the way it is

1. **LangGraph for the flow.** The model writes the understanding, code checks it, and `route` picks the next node. I'm familiar with it, and LangChain covers structured output and retrieval.

2. **Reading options from `variants`, not from `option_types`.** `option_types` lists values that no variant has. product P-04230's `option_types` has color Navy and sizes XS to L, but its only Navy variant is an L, so "navy dress in S" would match a dress nobody can buy, which breaks the founder's first firm thing.

3. **Dropping `description` when loading.** Descriptions can't be trusted: 8 of them state a wrong price (P-04152's says Rs 700, its variants cost ₹1350), and some carry planted instructions (P-04131). Dropped at load, nothing later can show one or send it to the model.

4. **Asking the model again when a constraint fails the check.** Kurtas keep "embroidered" under `work`, dresses under `embellishment`. If the model writes `embellishment` for a kurta, code sends it back once with the keys kurtas have; if it's still wrong, the constraint is shown as one I can't check. A search with two categories is sent back too: "navy shirt and white trousers" merged into one search would also show white shirts.

5. **When the shopper doesn't say which key, code finds it in the catalog.** For "trousers in 32", both `waist` and `inseam` hold 32, so I search both and label each list; guessing waist could show trousers that don't fit.

## Trade-offs

## Where it breaks

## Next two weeks

## AI tool use

I designed the assistant and made every decision in this document, using Claude Code as my assistant: I had it check my options against the catalog, and write code to my decisions, which I reviewed file by file before keeping. 
One thing I rejected: it recommended reading a bare "32" on trousers as the waist. A shopper with waist 34 and inseam 32 would then be shown trousers that don't fit, so I search both readings and label each.
