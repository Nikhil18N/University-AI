-- SRU Buddy: Adaptive Language Intelligence (docs/75-adaptive-language-intelligence-dec-2026.md)
-- Paste into the Supabase SQL Editor and run. Safe to run more than once: every statement is IF NOT EXISTS.
-- It only ADDS nullable columns, indexes and one table; no data is changed or deleted, no existing policy is touched.
-- Same schema as the Alembic migration n4o5p6q7r890_add_language_preferences.py (the app runs that one itself
-- on deploy when migrations are on; running both is harmless).
--
-- Where the data lives:
--   * The student's preference is in their profile (public.user_memories, keys agent.preferred_language,
--     agent.preferred_script, agent.auto_language_switch, agent.language_preference_updated_at,
--     agent.last_detected_language). No new profile table, so no new personal-data store to secure.
--   * prospective_leads gets a copy for admissions staff (BCP 47 language tag, ISO 15924 script code).
--   * turn_telemetry gets the detected and the reply language of each chat turn (trends; no message text).
--   * language_preference_events: one row per explicit change, keyed by chat session id only (no name, phone,
--     e-mail); deleted together with the profile when a student asks to be forgotten (DELETE /api/v1/agent/profile).
-- Security: RLS is enabled on the new table with no policy, and anon / authenticated get no rights, like the other
-- tables (the API connects as the table owner; the frontend never receives database credentials).

BEGIN;

ALTER TABLE public.prospective_leads
    ADD COLUMN IF NOT EXISTS preferred_language VARCHAR(16),
    ADD COLUMN IF NOT EXISTS preferred_script VARCHAR(8),
    ADD COLUMN IF NOT EXISTS last_detected_language VARCHAR(16),
    ADD COLUMN IF NOT EXISTS language_preference_updated_at TIMESTAMPTZ;
COMMENT ON COLUMN public.prospective_leads.preferred_language IS
    'Language the student explicitly chose (BCP 47, e.g. te). NULL = not chosen / auto-detect.';
COMMENT ON COLUMN public.prospective_leads.preferred_script IS
    'Reply script the student chose (ISO 15924: Latn = English letters, Telu, Deva, ...).';
COMMENT ON COLUMN public.prospective_leads.last_detected_language IS
    'Language detected automatically from the student''s messages. Not a choice; never used to infer anything else.';
CREATE INDEX IF NOT EXISTS idx_leads_preferred_language ON public.prospective_leads (preferred_language);

ALTER TABLE public.turn_telemetry
    ADD COLUMN IF NOT EXISTS detected_language VARCHAR(16),
    ADD COLUMN IF NOT EXISTS response_language VARCHAR(16),
    ADD COLUMN IF NOT EXISTS response_script VARCHAR(8),
    ADD COLUMN IF NOT EXISTS language_confidence DOUBLE PRECISION;
CREATE INDEX IF NOT EXISTS idx_turn_telemetry_language ON public.turn_telemetry (created_at, response_language);

CREATE TABLE IF NOT EXISTS public.language_preference_events (
    id UUID PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL,
    previous_language VARCHAR(16),
    new_language VARCHAR(16),
    previous_script VARCHAR(8),
    new_script VARCHAR(8),
    auto_language_switch BOOLEAN NOT NULL DEFAULT TRUE,
    source VARCHAR(16) NOT NULL,            -- onboarding | settings | chat
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_language_preference_events_session_id
    ON public.language_preference_events (session_id);
CREATE INDEX IF NOT EXISTS idx_lang_events_created ON public.language_preference_events (created_at);
ALTER TABLE public.language_preference_events ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
    EXECUTE 'REVOKE ALL ON public.language_preference_events FROM anon';
  END IF;
  IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
    EXECUTE 'REVOKE ALL ON public.language_preference_events FROM authenticated';
  END IF;
END $$;

COMMIT;

-- Check (read-only): the new columns and the table, and that RLS is on.
SELECT table_name, column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'public'
  AND ((table_name = 'prospective_leads' AND column_name IN
        ('preferred_language', 'preferred_script', 'last_detected_language', 'language_preference_updated_at'))
    OR (table_name = 'turn_telemetry' AND column_name IN
        ('detected_language', 'response_language', 'response_script', 'language_confidence'))
    OR table_name = 'language_preference_events')
ORDER BY table_name, column_name;
SELECT relname, relrowsecurity FROM pg_class WHERE relname = 'language_preference_events';
