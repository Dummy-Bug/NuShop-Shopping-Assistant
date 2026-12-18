from pydantic import BaseModel, Field


class HelpAnswer(BaseModel):
    section_id: str | None = Field(
        description="The id of the one section that answers the question, copied exactly. "
        "null when no section answers it."
    )
    answer: str | None = Field(
        description="The answer to the shopper, written only from that section. "
        "null when section_id is null."
    )
