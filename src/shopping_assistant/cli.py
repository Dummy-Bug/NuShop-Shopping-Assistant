import asyncio
import sys

from shopping_assistant.catalog import load_catalog
from shopping_assistant.graph import ModelError, build_chat_model, build_graph
from shopping_assistant.prompt import build_prompt
from shopping_assistant.settings import Settings


def main() -> None:
    message = " ".join(sys.argv[1:])

    settings = Settings()
    graph = build_graph(build_chat_model(settings), build_prompt(load_catalog()))

    try:
        state = asyncio.run(graph.ainvoke({"message": message}))
    except ModelError as error:
        sys.exit(f"Couldn't get an answer from {settings.chat_model}: {error}")

    print(state["understanding"].model_dump_json(indent=2))
