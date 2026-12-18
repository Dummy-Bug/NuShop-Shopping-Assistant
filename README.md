# NuShop shopping assistant

## Install

Needs [uv](https://docs.astral.sh/uv/). It installs the pinned dependencies and the right Python by itself.

```bash
uv sync
cp .env.example .env
```

Then fill in `CHAT_MODEL` and `CHAT_API_KEY` in `.env`.

## Run one message

```bash
uv run shopping-assistant "navy shirt in L under 1500"
```

## Run the eval

```bash
make eval
```

Without make, the same thing:

```bash
uv run python eval/run.py
```

It sends the 18 product messages and 17 help questions in `eval/cases.yaml` through the assistant, 2 seconds apart. It prints one line per message, with the reason under each mistake, then the counts below.

## What the numbers mean

Each kind of mistake gets its own count, because they cost the shop different amounts.

**Products.** Each message in `eval/cases.yaml` comes with what it asks for, written by hand. Code works out every variant that qualifies, with the same filter the search uses, and compares that with the first three products of each list the reply shows.

| Count | What happened | What it costs |
|---|---|---|
| `right` | Every item shown qualifies, and every list that should have items shows some | |
| `wrong item shown` | An item breaks something the shopper asked for: over budget, sold out in their size, the wrong colour | The most. The founder's first rule |
| `showed nothing, though some qualify` | Items qualify, but the reply showed none of them | A lost sale, said plainly |
| `model error, not judged` | The model call failed, such as a timeout | Says nothing about the answer |

A bare number such as "black trousers in 32" has two right readings, waist and inseam, so the reply must show a list for each.

**Help.** Each question comes with the sections a right reply may cite, or `null` where "nothing found" is the right reply.

| Count | What happened | What it costs |
|---|---|---|
| `right` | The reply cites one of those sections, or says nothing was found when that is right | |
| `made-up answer` | The reply cites a section that doesn't answer the question | High. The founder's second rule |
| `no answer, though a section covers it` | The reply says nothing was found, though a section answers it | A lost answer, said plainly |
| `model error, not judged` | The model call failed | Says nothing about the answer |

## Results

| Model | Products right | Wrong item | Nothing shown | Help right | Made-up | No answer | Model errors | Time |
|---|---|---|---|---|---|---|---|---|
| `google_genai:gemini-2.5-flash` | 17 of 18 | 1 | 0 | 16 of 17 | 1 | 0 | 0 | 1 min 50 |
| `google_genai:gemini-3.8-flash` | 17 of 18 | 1 | 0 | 17 of 17 | 0 | 0 | 0 | 17 min |
| `groq:openai/gpt-oss-120b` | 17 of 18 | 1 | 0 | 16 of 17 | 0 | 1 | 0 | 10 min |

Times are for a whole run on free tiers, with 2 seconds between messages.

`.env.example` names `gemini-3.8-flash` because it made the fewest mistakes. It is also the slowest, but here a wrong answer costs more than a slow one. Any `provider:model` that LangChain's `init_chat_model` knows should work, with that provider's package installed; Gemini and Groq are installed and were run.

## The numbers I'm not happy with

1. **Wrong item shown: "black trousers wesit 32".** The model reads the waist correctly, but code trusts a field only when the message spells its name, so the typo also gets an inseam list. The shopper sees trousers that may not fit.
2. **Made-up answer: "is pickup free if I return something"** on `gemini-2.5-flash`. It cites the exchanges section, the only one that says pickup is free. No section says so for returns, so the right reply is "nothing found". `gemini-3.8-flash` and `groq:openai/gpt-oss-120b` get it right.
3. **No answer: "which shirt size fits a 42 inch chest"** on `groq:openai/gpt-oss-120b`. The read step sent it to "neither" instead of the help desk, so the size guide never got a chance to answer.

## What the eval doesn't measure

- **Whether a help answer's words match its section.** It checks which section is cited, not what the answer says about it.
- **The search's own filter.** The right answer is worked out with the same filter, so a bug in it would go unseen. The eval measures how the message is read, not the filter.
- **Vague or mixed-language messages**, such as "something for a wedding" or "500ml doodh chahiye", follow-up turns, and which items come first.
- **Small differences between models.** With 35 handwritten rows, one mistake moves a count by one, so a gap of one between two models means little.
