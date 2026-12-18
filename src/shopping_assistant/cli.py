import asyncio
import sys

from shopping_assistant.graph import ModelError, build_chat_model, build_graph
from shopping_assistant.help_desk.articles import load_sections
from shopping_assistant.products.catalog import load_catalog
from shopping_assistant.prompts.answer_help_queries import build_help_prompt
from shopping_assistant.prompts.read_user_query import build_prompt
from shopping_assistant.settings import Settings, load_config


def main() -> None:
    message = " ".join(sys.argv[1:])

    settings = Settings()
    products = load_catalog()
    sections = load_sections()
    graph = build_graph(
        build_chat_model(settings),
        build_prompt(products),
        products,
        build_help_prompt(sections),
        sections,
        load_config(),
    )

    try:
        state = asyncio.run(graph.ainvoke({"message": message}))
    except ModelError as error:
        sys.exit(f"Couldn't get an answer from {settings.chat_model}: {error}")

    print(state["reply"])
