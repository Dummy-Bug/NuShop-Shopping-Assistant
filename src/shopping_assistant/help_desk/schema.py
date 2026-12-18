from pydantic import BaseModel, Field


class HelpAnswer(BaseModel):
    topic: str = Field(
        description="What the shopper's question is about, in two to four words, "
        "such as size exchange or express delivery cost."
    )
    section_id: str | None = Field(
        description="The id of the one section about that same topic that answers the question, "
        "copied exactly. null when no section answers it."
    )
    answer: str | None = Field(
        description="The answer to the shopper, written only from that section. "
        "null when section_id is null."
    )
