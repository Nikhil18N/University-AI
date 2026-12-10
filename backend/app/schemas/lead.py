"""Pydantic schemas for prospective student leads and admissions inquiries."""

import re
from datetime import datetime
from uuid import UUID

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator


class LeadCreate(BaseModel):
    """Payload to capture a prospective student lead."""

    name: str = Field(..., min_length=2, max_length=255, description="Full name of prospective student")
    phone: str = Field(..., min_length=10, max_length=20, description="Contact phone or mobile number")
    email: str | None = Field(None, max_length=255, description="Optional email address")
    program_interest: str | None = Field(None, max_length=255, description="Program/branch interested in")
    score: str | None = Field(None, max_length=100, description="Marks, percentage, or rank")
    exam_type: str | None = Field(None, max_length=100, description="Board or qualifying exam (Inter, CBSE, JEE, etc.)")
    source: str = Field("chat_inquiry", max_length=50, description="Lead source: chat_inquiry or scholarship_calculator")
    conversation_id: UUID | None = Field(None, description="Associated chat conversation ID")
    metadata: dict | None = Field(None, description="Optional additional context")
    # Hostel interest and regional personalization (docs/74). Optional: a lead without them is unchanged.
    home_state: str | None = Field(None, max_length=100, description="Home state from the approved list")
    hostel_interested: bool | None = Field(None, description="The student confirmed they plan to stay in the hostel")
    hostel_interest_at: datetime | None = None
    state_captured_at: datetime | None = None

    @field_validator("home_state")
    @classmethod
    def validate_home_state(cls, v: str | None) -> str | None:
        return canonical_home_state(v)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Student name must be at least 2 characters")
        return cleaned

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        clean = re.sub(r"[^\d+]", "", v)
        digits = re.sub(r"[^\d]", "", v)
        if len(digits) < 10:
            raise ValueError("Phone number must contain at least 10 digits")
        return clean


def canonical_home_state(v: str | None) -> str | None:
    """The approved name for a home state ("telangana", "TS" -> "Telangana"); anything else is refused."""
    if v is None or not str(v).strip():
        return None
    from app.sru_agent import home_states

    state = home_states.by_name(str(v).strip()) or home_states.normalize(str(v))
    if state is None:
        raise ValueError("home_state must be one of the 28 states, 8 union territories or 'Outside India'")
    return state.name


class LeadStatusUpdate(BaseModel):
    """Payload to update conversion status of a lead."""

    status: str = Field(..., description="Lead status: interested, contacted, applied, enrolled, rejected")


class LeadResponse(BaseModel):
    """Full prospective lead record."""

    id: UUID
    name: str
    phone: str
    email: str | None = None
    program_interest: str | None = None
    score: str | None = None
    exam_type: str | None = None
    source: str
    conversation_id: UUID | None = None
    status: str
    created_at: datetime
    metadata: dict | None = Field(None, validation_alias=AliasChoices("metadata_", "metadata"))
    home_state: str | None = None
    hostel_interested: bool = False
    hostel_interest_at: datetime | None = None
    state_captured_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    @field_validator("hostel_interested", mode="before")
    @classmethod
    def unsaved_is_false(cls, v) -> bool:
        return bool(v)          # a lead object not yet saved has None (the database default is FALSE)


class LeadListResponse(BaseModel):
    """Paginated list of prospective student leads."""

    total: int
    items: list[LeadResponse]


class LeadStatsResponse(BaseModel):
    """Summary KPI metrics for admissions leads."""

    total_leads: int
    chat_leads: int
    calculator_leads: int
    today_leads: int
    enrolled_leads: int


class HostelStateCount(BaseModel):
    """Unique hostel-interested students from one home state."""

    state: str
    code: str
    count: int


class HostelInsightsResponse(BaseModel):
    """Admin: Hostel Interest & Regional Insights (docs/74). Counts are unique students (one per mobile number)."""

    total_interested: int
    telangana: int
    other_states: int
    outside_india: int
    not_provided: int
    states_represented: int
    completion_rate: float = Field(..., description="Share of interested students who gave their home state, 0-100")
    by_state: list[HostelStateCount]
    date_from: datetime | None = None
    date_to: datetime | None = None
