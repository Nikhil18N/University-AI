"""adaptive language intelligence: language fields on leads and telemetry, preference change events

Revision ID: n4o5p6q7r890
Revises: m3n4o5p6q789
Create Date: 2026-12-10 12:00:00.000000

docs/75. The student's language preferences live in their profile (user_memories, keys agent.preferred_language,
agent.preferred_script, agent.auto_language_switch, ...): no new profile table. This migration adds:
  * prospective_leads: a copy of the explicit preference for admissions staff, and the last detected language;
  * turn_telemetry: the detected and the reply language of each turn (trends, detection quality);
  * language_preference_events: one row per explicit change (session id only; deleted with the profile).
Idempotent (IF NOT EXISTS), so it is safe on a database where supabase/adaptive_language.sql (the same
schema for the Supabase SQL Editor) already ran. Row level
security is enabled on the new table with no policy (the API connects as the owner), like every other table
(j0k1l2m3n456). No data is changed.
"""

from alembic import op

revision = "n4o5p6q7r890"
down_revision = "m3n4o5p6q789"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE prospective_leads
            ADD COLUMN IF NOT EXISTS preferred_language VARCHAR(16),
            ADD COLUMN IF NOT EXISTS preferred_script VARCHAR(8),
            ADD COLUMN IF NOT EXISTS last_detected_language VARCHAR(16),
            ADD COLUMN IF NOT EXISTS language_preference_updated_at TIMESTAMPTZ
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_leads_preferred_language ON prospective_leads (preferred_language)")
    op.execute(
        """
        ALTER TABLE turn_telemetry
            ADD COLUMN IF NOT EXISTS detected_language VARCHAR(16),
            ADD COLUMN IF NOT EXISTS response_language VARCHAR(16),
            ADD COLUMN IF NOT EXISTS response_script VARCHAR(8),
            ADD COLUMN IF NOT EXISTS language_confidence DOUBLE PRECISION
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_turn_telemetry_language ON turn_telemetry (created_at, response_language)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS language_preference_events (
            id UUID PRIMARY KEY,
            session_id VARCHAR(64) NOT NULL,
            previous_language VARCHAR(16),
            new_language VARCHAR(16),
            previous_script VARCHAR(8),
            new_script VARCHAR(8),
            auto_language_switch BOOLEAN NOT NULL DEFAULT TRUE,
            source VARCHAR(16) NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS ix_language_preference_events_session_id "
               "ON language_preference_events (session_id)")
    op.execute("CREATE INDEX IF NOT EXISTS idx_lang_events_created ON language_preference_events (created_at)")
    op.execute("ALTER TABLE language_preference_events ENABLE ROW LEVEL SECURITY")
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
            EXECUTE 'REVOKE ALL ON public.language_preference_events FROM anon';
          END IF;
          IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
            EXECUTE 'REVOKE ALL ON public.language_preference_events FROM authenticated';
          END IF;
        END $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS language_preference_events")
    op.execute("DROP INDEX IF EXISTS idx_turn_telemetry_language")
    op.execute(
        """
        ALTER TABLE turn_telemetry
            DROP COLUMN IF EXISTS language_confidence,
            DROP COLUMN IF EXISTS response_script,
            DROP COLUMN IF EXISTS response_language,
            DROP COLUMN IF EXISTS detected_language
        """
    )
    op.execute("DROP INDEX IF EXISTS idx_leads_preferred_language")
    op.execute(
        """
        ALTER TABLE prospective_leads
            DROP COLUMN IF EXISTS language_preference_updated_at,
            DROP COLUMN IF EXISTS last_detected_language,
            DROP COLUMN IF EXISTS preferred_script,
            DROP COLUMN IF EXISTS preferred_language
        """
    )
