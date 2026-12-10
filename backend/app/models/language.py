"""Language preference changes (docs/75): when a student explicitly changes their reply language or script.

The current preference lives in the student's profile (user_memories, keys agent.preferred_language etc.); this
table only records the CHANGES, for the admin "Language & Regional Insights" trends. Rows are tied to the chat
session id (no name or phone number) and are deleted with the profile (Settings > Forget my details).
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Index, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class LanguagePreferenceEvent(Base):
    __tablename__ = "language_preference_events"
    __table_args__ = (Index("idx_lang_events_created", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    previous_language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    new_language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    previous_script: Mapped[str | None] = mapped_column(String(8), nullable=True)
    new_script: Mapped[str | None] = mapped_column(String(8), nullable=True)
    auto_language_switch: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # onboarding (the first-visit form), settings (in-chat settings) or chat ("from now on, speak in Hindi")
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
