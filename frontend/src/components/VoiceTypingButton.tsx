import { useI18n } from "../i18n";
import type { VoiceError } from "../utils/voiceTyping";

/* The mic button in the chat box and the one-line status above the box (Dec 2026). While listening the button
   shows a stop square, so it is clear that a tap ends voice typing. */

interface ButtonProps {
  listening: boolean;
  disabled?: boolean;
  onToggle: () => void;
}

export function VoiceTypingButton({ listening, disabled, onToggle }: ButtonProps) {
  const { t } = useI18n();
  const label = listening ? t("voice.stop") : t("voice.start");
  return (
    <button
      type="button"
      className={`sru-widget-voice-btn ${listening ? "listening" : ""}`}
      onClick={onToggle}
      disabled={disabled}
      title={label}
      aria-label={label}
      aria-pressed={listening}
    >
      {listening ? (
        <svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="5" y="5" width="14" height="14" rx="3" fill="currentColor" />
        </svg>
      ) : (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
          <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
          <line x1="12" y1="19" x2="12" y2="22" />
        </svg>
      )}
    </button>
  );
}

const ERROR_KEY: Record<VoiceError, string> = {
  no_speech: "voice.no_speech",
  blocked: "voice.blocked",
  no_mic: "voice.no_mic",
  network: "voice.network",
  failed: "voice.failed",
  english_only: "voice.english_only",
};

interface StatusProps {
  listening: boolean;
  error: VoiceError | null;
}

/** "Listening…" while the mic is on; a short, plain reason when voice typing could not work. */
export function VoiceTypingStatus({ listening, error }: StatusProps) {
  const { t } = useI18n();
  const text = listening ? t("voice.listening") : error ? t(ERROR_KEY[error]) : "";
  return (
    <div
      className={`sru-voice-status${listening ? " is-listening" : ""}${!listening && error ? " is-error" : ""}`}
      role="status"
      aria-live="polite"
    >
      {listening && <span className="sru-voice-dot" aria-hidden="true" />}
      {text}
    </div>
  );
}
