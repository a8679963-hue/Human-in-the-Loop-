from pydantic import BaseModel, Field
from typing import Literal


class LeadIn(BaseModel):
    """Schema for incoming form submissions."""
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=5, max_length=200)
    message: str = Field(..., min_length=5, max_length=2000)


class LeadScore(BaseModel):
    """Schema that the LLM must follow."""
    name: str = Field(description="Extracted contact name")
    company: str = Field(default="", description="Company name, if mentioned")
    request_summary: str = Field(description="One-sentence summary of the request")
    priority: int = Field(..., ge=1, le=5, description="Priority score from 1 to 5")
    category: Literal["qualified", "needs_review", "unqualified"]
    reason: str = Field(description="Why this score/category was chosen")