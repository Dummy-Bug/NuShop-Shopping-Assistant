import re
from pathlib import Path

import yaml
from langchain_core.documents import Document

from shopping_assistant.settings import PROJECT_ROOT

HELP_CENTRE_PATH = PROJECT_ROOT / "data" / "help_centre"

HeadingAndText = tuple[str | None, str]


def load_sections() -> list[Document]:
    sections: list[Document] = []
    for path in sorted(HELP_CENTRE_PATH.glob("*.md")):
        frontmatter, body = read_article(path)
        if frontmatter.get("status") != "current":
            continue
        for heading, text in split_by_heading(body):
            sections.append(make_section(frontmatter, heading, text))
    return sections


def read_article(path: Path) -> tuple[dict[str, object], str]:
    parts = path.read_text(encoding="utf-8").split("---", 2)
    if len(parts) < 3:
        return {}, ""
    frontmatter: dict[str, object] = yaml.safe_load(parts[1])
    body = parts[2]
    return frontmatter, body


def split_by_heading(body: str) -> list[HeadingAndText]:
    sections: list[HeadingAndText] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            add_section(sections, current_heading, current_lines)
            current_heading = line.removeprefix("## ").strip()
            current_lines = []
        elif line.strip():
            current_lines.append(line.strip())
    add_section(sections, current_heading, current_lines)
    return sections


def add_section(
    sections: list[HeadingAndText], heading: str | None, lines: list[str]
) -> None:
    if lines:
        text = " ".join(lines).replace("**", "")
        sections.append((heading, text))


def make_section(
    frontmatter: dict[str, object], heading: str | None, text: str
) -> Document:
    article_id = str(frontmatter["article_id"])
    section_id = article_id
    url = str(frontmatter["url"])
    if heading is not None:
        anchor = anchor_from_heading(heading)
        section_id = article_id + "#" + anchor
        url = url + "#" + anchor
    metadata = {
        "section_id": section_id,
        "article_id": article_id,
        "title": frontmatter["title"],
        "section": heading,
        "url": url,
        "version": frontmatter["version"],
        "last_updated": str(frontmatter["last_updated"]),
    }
    return Document(page_content=text, metadata=metadata)


def anchor_from_heading(heading: str) -> str:
    without_punctuation = re.sub(r"[^a-z0-9 -]", "", heading.lower())
    return without_punctuation.replace(" ", "-")
