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
