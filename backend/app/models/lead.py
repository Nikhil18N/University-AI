"""ProspectiveLead model for tracking student admissions inquiries, fees queries, and calculator leads."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, false, func, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProspectiveLead(Base):
    """Prospective student lead captured via chat inquiries or scholarship calculator."""

    __tablename__ = "prospective_leads"
    __table_args__ = (
        Index("idx_leads_home_state", "home_state"),
        Index("idx_leads_hostel_interest", "home_state", postgresql_where=text("hostel_interested = TRUE")),
        Index("idx_leads_preferred_language", "preferred_language"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    program_interest: Mapped[str | None] = mapped_column(String(255), nullable=True)
    score: Mapped[str | None] = mapped_column(String(100), nullable=True)
    exam_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(50), default="chat_inquiry", nullable=False)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(String(50), default="new", nullable=False)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # Hostel interest and regional personalization (docs/74, migration m3n4o5p6q789). home_state holds a name
    # from the approved list in app/sru_agent/home_states.py ("Telangana", ..., "Outside India"), never free text.
    home_state: Mapped[str | None] = mapped_column(String(100), nullable=True)
    hostel_interested: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
    hostel_interest_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    state_captured_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Adaptive Language Intelligence (docs/75, migration n4o5p6q7r890): a copy of the student's EXPLICIT language
    # choice for admissions staff (the profile in user_memories stays the source of truth), and, kept apart, the
    # language last detected in their messages. BCP 47 language tags, ISO 15924 script codes.
    preferred_language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    preferred_script: Mapped[str | None] = mapped_column(String(8), nullable=True)
    last_detected_language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    language_preference_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<ProspectiveLead {self.id} name={self.name} phone={self.phone} program={self.program_interest}>"
