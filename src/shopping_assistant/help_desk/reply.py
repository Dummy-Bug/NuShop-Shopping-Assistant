from langchain_core.documents import Document

from shopping_assistant.help_desk.schema import HelpAnswer
from shopping_assistant.settings import Config

NOTHING_FOUND = "I don't have anything on this in our help pages, so I don't want to guess."


def write_help_reply(help_answer: HelpAnswer, sections: list[Document], config: Config) -> str:
    reply = write_answer_or_admission(help_answer, sections, config.support_article)
    if config.show_reasoning:
        reply = "Understood as: a help question · topic: " + help_answer.topic + "\n" + reply
    return reply


def write_answer_or_admission(help_answer: HelpAnswer, sections: list[Document], support_article: str) -> str:
    section = find_section(sections, help_answer.section_id)
    if section is None:
        return write_admission(sections, support_article)

    answer = help_answer.answer
    if answer is None:
        answer = section.page_content
    return answer + "\n\n" + describe_citation(section)


def find_section(sections: list[Document], section_id: str | None) -> Document | None:
    if section_id is None:
        return None
    for section in sections:
        if section.metadata["section_id"] == section_id:
            return section
    return None


def describe_citation(section: Document) -> str:
    name: str = section.metadata["title"]
    if section.metadata["section"] is not None:
        name = name + " · " + section.metadata["section"]
    url: str = section.metadata["url"]
    article_id: str = section.metadata["article_id"]
    version = str(section.metadata["version"])
    last_updated: str = section.metadata["last_updated"]
    return (
        "From: " + name + "\n"
        + url + "\n"
        + article_id + " · version " + version + " · updated " + last_updated
    )


def write_admission(sections: list[Document], support_article: str) -> str:
    for section in sections:
        if section.metadata["article_id"] == support_article:
            support_url: str = section.metadata["url"]
            return NOTHING_FOUND + "\nSupport can help: " + support_url
    return NOTHING_FOUND
