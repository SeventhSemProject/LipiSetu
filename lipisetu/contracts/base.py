"""Base model and field types shared by every contract."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# IDs go into whitespace-separated TREC files, so they must not contain spaces.
Id = Annotated[str, Field(pattern=r"^\S+$")]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]


class Contract(BaseModel):
    """Unknown fields are errors, so a misspelled field name is caught early."""

    model_config = ConfigDict(extra="forbid")
