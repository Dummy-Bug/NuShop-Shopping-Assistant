from typing import TypedDict

from langchain.chat_models import BaseChatModel, init_chat_model
from langchain_core.documents import Document
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from shopping_assistant.help_desk.reply import write_help_reply
from shopping_assistant.help_desk.schema import HelpAnswer
from shopping_assistant.products.catalog import Product
from shopping_assistant.products.reply import write_reply
from shopping_assistant.settings import Config, Settings
from shopping_assistant.understanding.schema import Search, Understanding
from shopping_assistant.understanding.validate import clear_fields_not_named, fields_by_category, find_mistakes


class State(TypedDict, total=False):
    message: str
    understanding: Understanding
    mistakes: list[str]
    not_understood: list[Search]
    retried: bool
    help_answer: HelpAnswer
    reply: str


class ModelError(Exception):
    pass


def build_chat_model(settings: Settings) -> BaseChatModel:
    return init_chat_model(
        settings.chat_model,
        api_key=settings.chat_api_key,
        timeout=120,
        max_retries=2,
    )


def build_graph(
    chat_model: BaseChatModel,
    prompt: str,
    products: list[Product],
    help_prompt: str,
    sections: list[Document],
    config: Config,
) -> CompiledStateGraph[State, None, State, State]:
    model = chat_model.with_structured_output(Understanding, method="json_schema")
    help_model = chat_model.with_structured_output(HelpAnswer, method="json_schema")
    fields_of_category = fields_by_category(products)

    async def read(state: State) -> State:
        messages = [("system", prompt), ("human", state["message"])]
        mistakes = state.get("mistakes", [])
        if mistakes:
            messages.append(("ai", state["understanding"].model_dump_json()))
            messages.append(("human", ask_again(mistakes)))

        try:
            understanding = await model.ainvoke(messages)
        except Exception as error:
            raise ModelError(f"{type(error).__name__}: {error}") from error

        if not isinstance(understanding, Understanding):
            raise TypeError(f"The model did not return an Understanding: {understanding!r}")
        return {"understanding": understanding, "retried": len(mistakes) > 0}

    async def validate(state: State) -> State:
        mistakes: list[str] = []
        not_understood: list[Search] = []
        for search in state["understanding"].searches:
            clear_fields_not_named(search, state["message"])
            search_mistakes = find_mistakes(search, fields_of_category)
            if search_mistakes:
                mistakes.extend(search_mistakes)
                not_understood.append(search)
        return {"mistakes": mistakes, "not_understood": not_understood}

    def read_again_or_answer(state: State) -> str:
        if state["mistakes"] and not state["retried"]:
            return "read"
        if state["understanding"].route == "help":
            return "answer_help"
        return "answer"

    async def answer(state: State) -> State:
        return {"reply": write_reply(state["understanding"], state["not_understood"], products, config)}

    async def answer_help(state: State) -> State:
        messages = [("system", help_prompt), ("human", state["message"])]
        try:
            help_answer = await help_model.ainvoke(messages)
        except Exception as error:
            raise ModelError(f"{type(error).__name__}: {error}") from error

        if not isinstance(help_answer, HelpAnswer):
            raise TypeError(f"The model did not return a HelpAnswer: {help_answer!r}")
        return {"help_answer": help_answer, "reply": write_help_reply(help_answer, sections, config)}

    builder = StateGraph(State)
    builder.add_node("read", read)
    builder.add_node("validate", validate)
    builder.add_node("answer", answer)
    builder.add_node("answer_help", answer_help)
    builder.add_edge(START, "read")
    builder.add_edge("read", "validate")
    builder.add_conditional_edges("validate", read_again_or_answer, ["read", "answer", "answer_help"])
    builder.add_edge("answer", END)
    builder.add_edge("answer_help", END)
    return builder.compile()


def ask_again(mistakes: list[str]) -> str:
    lines = ["Your answer has these mistakes:"]
    for mistake in mistakes:
        lines.append("- " + mistake)
    lines.append("Write the whole answer again.")
    return "\n".join(lines)
