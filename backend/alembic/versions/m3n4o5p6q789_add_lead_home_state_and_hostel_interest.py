"""add home state and hostel interest to prospective_leads

Revision ID: m3n4o5p6q789
Revises: l2m3n4o5p678
Create Date: 2026-12-10 09:00:00.000000

Hostel interest and regional personalization (docs/74). Four nullable / defaulted columns on the existing
prospective_leads table, and two indexes for the admin insights. Idempotent (IF NOT EXISTS), so it is safe on a
database where the same SQL was already run by hand in the Supabase SQL editor. No data is changed, and row level
security on the table (j0k1l2m3n456) is kept as it is.
"""

from alembic import op

revision = "m3n4o5p6q789"
down_revision = "l2m3n4o5p678"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        ALTER TABLE prospective_leads
            ADD COLUMN IF NOT EXISTS home_state VARCHAR(100),
            ADD COLUMN IF NOT EXISTS hostel_interested BOOLEAN NOT NULL DEFAULT FALSE,
            ADD COLUMN IF NOT EXISTS hostel_interest_at TIMESTAMPTZ,
            ADD COLUMN IF NOT EXISTS state_captured_at TIMESTAMPTZ
        """
    )
    op.execute("CREATE INDEX IF NOT EXISTS idx_leads_home_state ON prospective_leads (home_state)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_leads_hostel_interest ON prospective_leads (home_state) "
        "WHERE hostel_interested = TRUE"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_leads_hostel_interest")
    op.execute("DROP INDEX IF EXISTS idx_leads_home_state")
    op.execute(
        """
        ALTER TABLE prospective_leads
            DROP COLUMN IF EXISTS state_captured_at,
            DROP COLUMN IF EXISTS hostel_interest_at,
            DROP COLUMN IF EXISTS hostel_interested,
            DROP COLUMN IF EXISTS home_state
        """
    )
