from typing import TypedDict

from langchain.chat_models import BaseChatModel, init_chat_model
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from shopping_assistant.settings import Settings
from shopping_assistant.understanding import Understanding


class State(TypedDict, total=False):
    message: str
    understanding: Understanding


class ModelError(Exception):
    pass


def build_chat_model(settings: Settings) -> BaseChatModel:
    return init_chat_model(
        settings.chat_model,
        api_key=settings.chat_api_key,
        timeout=30,
        max_retries=2,
    )


def build_graph(
    chat_model: BaseChatModel, prompt: str
) -> CompiledStateGraph[State, None, State, State]:
    model = chat_model.with_structured_output(Understanding)

    async def read(state: State) -> State:
        try:
            answer = await model.ainvoke([("system", prompt), ("human", state["message"])])
        except Exception as error:
            raise ModelError(f"{type(error).__name__}: {error}") from error

        if not isinstance(answer, Understanding):
            raise TypeError(f"The model did not return an Understanding: {answer!r}")
        return {"understanding": answer}

    builder = StateGraph(State)
    builder.add_node("read", read)
    builder.add_edge(START, "read")
    builder.add_edge("read", END)
    return builder.compile()
