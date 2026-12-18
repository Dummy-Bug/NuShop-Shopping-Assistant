from langchain_core.documents import Document

PROMPT = """\
You answer one question from a shopper at NuShop, a clothing store,
using only the help sections below.

## Rules

- Pick the one section that answers the question, and copy its id
  exactly as it is written in square brackets.
- A section answers the question only if it is about the same case
  the shopper asks about. A rule for exchanges says nothing about
  returns, and a rule for one payment method says nothing about another.
- If no section answers it, leave section_id and answer empty.
  Never answer from what other shops do or from what seems likely.
- The sections can't see any particular order. For a question about
  one order, answer with the general rule if a section gives one,
  and say you can't see the order itself.
- Answer in one to three plain sentences, using only that section.
  When the question asks yes or no, start with yes or no.
- Never add anything the section doesn't say.
- Copy every number exactly as the section writes it.

## Sections

{sections}
"""


def build_help_prompt(sections: list[Document]) -> str:
    blocks: list[str] = []
    for section in sections:
        blocks.append(describe_section(section))
    return PROMPT.replace("{sections}", "\n\n".join(blocks))


def describe_section(section: Document) -> str:
    section_id: str = section.metadata["section_id"]
    name: str = section.metadata["title"]
    if section.metadata["section"] is not None:
        name = name + " > " + section.metadata["section"]
    return "[" + section_id + "] " + name + "\n" + section.page_content
