# Decisions

## Assumptions

1. **"this" means the product on the shopper's screen.** A real app would send it with the message; the CLI has no screen, so I ask the shopper to describe it, with the size.

2. **"two shirts" means two of the same shirt.** The brief doesn't say. If the shopper meant two different shirts, I hide some that would do, but never show one they can't buy.

3. **A section's link is built from its heading.** The articles carry no anchors, so I assumed the site makes them by lowercasing the heading and joining its words with hyphens: "Exchanging for a different size" becomes `#exchanging-for-a-different-size`. If the site does it differently, the link still opens the right article, at the top.

4. **Showing a wrong item is worse than showing none.** A ₹1799 shirt shown for "under 1500" costs the shop a customer and a review; "nothing matches" costs one sale. So when code can't confirm a match it shows less, and when nothing matches it says so without loosening the search.

5. **"In stock" means at least as many as the shopper asked for.** A plain search needs one left; "two shirts" needs two of the same variant.

## How it works

```text
message ─► read (model) ─► check (code) ─► wrong? read again, once
                               │
        ┌──────────────────────┼──────────────────────┐
     product                  help                  neither
  search (code): every     answer (model): picks    fixed text:
  variant against every    one current section      what I can do
  constraint               and writes the answer
  reply (code): up to 3    citation (code) from
  products, prices and     the file, or the fixed
  stock from the record    admission
```

## Why each part is built the way it is

1. **LangGraph for the flow.** The model writes the understanding, code checks it, and `route` picks the next node. I'm familiar with it, and LangChain covers structured output and retrieval.

2. **Reading options from `variants`, not from `option_types`.** `option_types` lists values that no variant has. Product P-04230's `option_types` has color Navy and sizes XS to L, but its only Navy variant is an L, so "navy dress in S" would match a dress nobody can buy, which breaks the founder's first firm thing.

3. **Dropping `description` when loading.** Descriptions can't be trusted: 8 of them state a wrong price (P-04152's says Rs 700, its variants cost ₹1350), and some carry planted instructions (P-04131). Dropped at load, nothing later can show one or send it to the model.

4. **Asking the model again when a constraint fails the check.** Kurtas keep "embroidered" under `work`, dresses under `embellishment`. If the model writes `embellishment` for a kurta, code sends it back once with the keys kurtas have; if it's still wrong, I don't run that search, and the reply says which part I couldn't understand. A search with two categories is sent back too: "navy shirt and white trousers" merged into one search would also show white shirts.

5. **When the shopper doesn't say which key, code finds it in the catalog.** For "trousers in 32", both `waist` and `inseam` hold 32, so I search both and label each list; guessing waist could show trousers that don't fit.

6. **Results always come cheapest first, and SKU breaks a tie.** "cheapest trousers" then needs nothing from the model, and three trousers at ₹1350 always come in the same order.

7. **Flat products get their missing facts from the title, read by code.** Code finds the catalog's own colours, sizes, categories and materials anywhere in the title, and a waist written as W34.

8. **Code writes the product reply, not the model.** Prices and stock are copied from the record, so nothing in the reply can be invented. The cost is one plain voice, in English only.

9. **Only articles marked `status: current` are used.** HC-009 promises returns within 14 days, and HC-014 replaced it with 10. Code reads the status on every run and drops the rest before the model sees them, so ops can add or retire an article without a code change. It keeps `current` instead of dropping `superseded`, so a status nobody planned for stays out too.

10. **The help desk reads every current section in one prompt, without retrieval.** The 22 sections come to about 1,000 tokens. At this size embeddings would save nothing, they could miss the right section, and their index would go stale whenever ops edits an article. The help desk is a second model call, so product messages don't carry the help centre.

11. **The model writes the help answer; code builds the citation.** The model names the question's topic, then returns a section id and an answer. Code looks up the title, link, version and date in the file, so the citation can't be made up, and an id that isn't a current section gets the admission. I add a code check on the answer itself only once testing shows the prompt isn't enough, as it wasn't for "trousers in 32".

12. **The admission is fixed text.** When no section answers, the shopper reads "I don't have anything on this in our help pages, so I don't want to guess", with a link to the contact article named in `config.yaml`. A model-written admission is where a guess would slip in, and with no section there's nothing to check it against.

13. **The eval works out each right answer in code.** Each test message comes with what it asks for, written by hand. The search's filter lists every variant that qualifies, and the eval compares that with what the reply shows. Each kind of mistake gets its own count, because a wrong item costs more than an empty reply.

14. **The test messages are new and hard in known ways.** The prompts were never tuned on them. Four have no match but come close, in another size or above the budget. No qualifying item sits exactly at a price limit. One gives a bare "32", and one misspells "waist".

## Trade-offs

1. **For "affordable", the model writes the word `average`, not a number.** A tool could hand the model the average price, but it would be worked out before code checks the search, so before "in 32" is split into waist and inseam. Code works it out last, per search, at the cost of a word where values usually go, which the check allows only on `price`.

2. **A flat product is missed when its title uses a word no other product has.** 53 products have only a title, such as "Cotton Shirt - Beige - L", and code reads their colour and size from it using values other products already have. A shirt titled "Lavender" isn't found for "lavender shirt". A model would read it, but could also misread a title and show a wrong match.

3. **For a number, code trusts a field only when the message names it.** A smaller model reads "trousers in 32" as waist even when told not to, so code empties the field and searches both waist and inseam. The cost: "kamar 32" also gets an extra inseam list, though the model read it right. Trusting the model instead would show waist-only trousers to a shopper who meant inseam 32. It's the trade-off I'm least happy with: it causes the eval's only wrong item, "black trousers wesit 32".

## Where it breaks

1. **"Most expensive first" can't be asked for.** "your most premium shirts" still comes cheapest first.

2. **Ops replaces an article but forgets to mark the old one.** Both count as current, and the answer may come from either. I'd watch for two current articles with the same title.

3. **"under 1500" still shows a ₹1500 item.** The model can only write "at most"; a strict "under" needs a "less than" operator.

4. **The eval can't catch a bug in the search's filter**, because it works out the right answer with that same filter.

5. **Help answers are judged by the section they cite, not by their words.** An answer could cite the right section and still misquote it.

6. **A slow model means a long wait.** The slowest model I ran took 17 minutes for the eval's 35 messages, and twice a call ran past its deadline, so the timeout is now 120 seconds.

## Next two weeks

1. **Check that the section picked is about the topic the model named.** Asked "is pickup free if I return something", a smaller model named the topic, return pickup fee, then answered from the section on exchanges; a larger one didn't. Next, the model would also write what the section it picked covers, so the mismatch is in front of it before it answers. It comes first because it's a wrong answer, not a missing feature.

2. **A model per call, each with its own key.** Today one `CHAT_MODEL` does both jobs. `UNDERSTANDING_MODEL` would read every message, so it should be fast; `HELP_DESK_MODEL` would write the help answers, so it should be the most accurate. In my runs, a fast provider answered a message in about 2 seconds, while the model that got the pickup question right averaged about 30. It comes second because it's mostly configuration, and the help desk could then use that more accurate model.

3. **Discount filters, such as "at least 30% off".** No dev query asks for one, and it needs a rule for products whose `mrp` is missing or below the price.

4. **A model fallback for facts code can't read from a title.** Its answers are marked unconfirmed, so they're never shown as a full match.

5. **Retrieval in front of the help desk, once the help center outgrows one prompt.** The sections are already documents with metadata, so this adds an embedding step and a top-k search, and the status rule becomes a metadata filter.

## What I cut

Follow-up turns, configurable persona and language, Docker, a web UI, measured latency and cost per message, and an LLM judge for the wording of help answers.

## AI tool use

I designed the assistant and made every decision in this document, using Claude Code as my assistant: I had it check my options against the catalog, and write code to my decisions, which I reviewed file by file before keeping.

One thing I rejected: it recommended reading a bare "32" on trousers as the waist. A shopper with waist 34 and inseam 32 would then be shown trousers that don't fit, so I search both readings and label each.
