import asyncio
from pathlib import Path
from typing import cast

import yaml
from langchain_core.documents import Document
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from shopping_assistant.graph import ModelError, State, build_chat_model, build_graph
from shopping_assistant.help_desk.articles import load_sections
from shopping_assistant.help_desk.reply import find_section
from shopping_assistant.products.catalog import Product, load_catalog
from shopping_assistant.products.reply import describe_constraints
from shopping_assistant.products.search import ProductMatch, run_search
from shopping_assistant.prompts.answer_help_queries import build_help_prompt
from shopping_assistant.prompts.read_user_query import build_prompt
from shopping_assistant.settings import Settings, load_config
from shopping_assistant.understanding.schema import Constraint, Search

CASES_PATH = Path(__file__).parent / "cases.yaml"
SECONDS_BETWEEN_MESSAGES = 2

RIGHT = "right"
WRONG_ITEM = "wrong item shown"
NOTHING_SHOWN = "showed nothing, though some qualify"
MADE_UP = "made-up answer"
NO_ANSWER = "no answer, though a section covers it"
MODEL_ERROR = "model error, not judged"

Graph = CompiledStateGraph[State, None, State, State]


class ProductCase(BaseModel):
    message: str
    asks_for: list[Constraint]


class HelpCase(BaseModel):
    question: str
    right_sections: list[str | None]


class Cases(BaseModel):
    products: list[ProductCase]
    help: list[HelpCase]


def main() -> None:
    asyncio.run(run_eval())


async def run_eval() -> None:
    settings = Settings()
    config = load_config()
    products = load_catalog()
    sections = load_sections()
    graph = build_graph(
        build_chat_model(settings),
        build_prompt(products),
        products,
        build_help_prompt(sections),
        sections,
        config,
    )
    cases = load_cases()
    print("model:", settings.chat_model)
    print()

    product_counts = await run_product_cases(graph, cases.products, products, config.max_results)
    help_counts = await run_help_cases(graph, cases.help, sections)

    print_counts("Products", product_counts)
    print_counts("Help", help_counts)


def load_cases() -> Cases:
    text = CASES_PATH.read_text(encoding="utf-8")
    return Cases.model_validate(yaml.safe_load(text))


async def run_product_cases(
    graph: Graph, cases: list[ProductCase], products: list[Product], max_results: int
) -> dict[str, int]:
    counts = {RIGHT: 0, WRONG_ITEM: 0, NOTHING_SHOWN: 0, MODEL_ERROR: 0}
    for case in cases:
        state = await ask(graph, case.message)
        if state is None:
            counts[MODEL_ERROR] += 1
            continue

        outcome = judge_product_reply(case, state, products, max_results)
        counts[outcome] += 1
        print_outcome(outcome, case.message, describe_product_reply(state))
    return counts


async def run_help_cases(graph: Graph, cases: list[HelpCase], sections: list[Document]) -> dict[str, int]:
    counts = {RIGHT: 0, MADE_UP: 0, NO_ANSWER: 0, MODEL_ERROR: 0}
    for case in cases:
        state = await ask(graph, case.question)
        if state is None:
            counts[MODEL_ERROR] += 1
            continue

        cited = find_cited_section(state, sections)
        outcome = judge_help_reply(case, cited)
        counts[outcome] += 1
        print_outcome(outcome, case.question, describe_help_reply(state, cited))
    return counts


async def ask(graph: Graph, message: str) -> State | None:
    await asyncio.sleep(SECONDS_BETWEEN_MESSAGES)
    try:
        return cast(State, await graph.ainvoke({"message": message}))
    except ModelError as error:
        print_outcome(MODEL_ERROR, message, str(error))
        return None


def judge_product_reply(case: ProductCase, state: State, products: list[Product], max_results: int) -> str:
    readings = run_search(products, Search(constraints=case.asks_for))
    shown_skus = find_shown_skus(state, products, max_results)

    right_skus: list[str] = []
    for reading in readings:
        right_skus.extend(skus_of(reading.matches))
    for sku in shown_skus:
        if sku not in right_skus:
            return WRONG_ITEM

    for reading in readings:
        if reading.matches and not shows_any_of(shown_skus, skus_of(reading.matches)):
            return NOTHING_SHOWN
    return RIGHT


def shows_any_of(shown_skus: list[str], skus: list[str]) -> bool:
    for sku in skus:
        if sku in shown_skus:
            return True
    return False


def find_shown_skus(state: State, products: list[Product], max_results: int) -> list[str]:
    shown_skus: list[str] = []
    if state["understanding"].route != "product":
        return shown_skus

    for search in state["understanding"].searches:
        if search in state["not_understood"] or search.refers_to_unseen_product:
            continue
        for result in run_search(products, search):
            shown_skus.extend(skus_of(result.matches[:max_results]))
    return shown_skus


def skus_of(matches: list[ProductMatch]) -> list[str]:
    skus: list[str] = []
    for match in matches:
        for variant in match.variants:
            skus.append(variant.sku)
    return skus


def describe_product_reply(state: State) -> str:
    understanding = state["understanding"]
    if understanding.route != "product":
        return "routed to " + understanding.route

    readings: list[str] = []
    for search in understanding.searches:
        readings.append(describe_constraints(search.constraints, search.quantity))
    return "read as: " + " | ".join(readings)


def find_cited_section(state: State, sections: list[Document]) -> str | None:
    if "help_answer" not in state:
        return None

    section = find_section(sections, state["help_answer"].section_id)
    if section is None:
        return None
    section_id: str = section.metadata["section_id"]
    return section_id


def judge_help_reply(case: HelpCase, cited: str | None) -> str:
    if cited in case.right_sections:
        return RIGHT
    if cited is None:
        return NO_ANSWER
    return MADE_UP


def describe_help_reply(state: State, cited: str | None) -> str:
    if "help_answer" not in state:
        return "routed to " + state["understanding"].route
    if cited is None:
        return "cited nothing"
    return "cited " + cited


def print_outcome(outcome: str, message: str, detail: str) -> None:
    print(f"{outcome:<40}{message}")
    if outcome != RIGHT:
        print("    " + detail)


def print_counts(title: str, counts: dict[str, int]) -> None:
    print()
    print(f"{title}: {sum(counts.values())} messages")
    for name, count in counts.items():
        print(f"  {name:<40}{count:>3}")


if __name__ == "__main__":
    main()
