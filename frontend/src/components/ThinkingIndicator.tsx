import { useState, useEffect } from "react";
import "./ThinkingIndicator.css";

interface Props {
  /** What the agent is really doing right now (from the server), e.g. "Calculating your fee". */
  activeToolLabel?: string | null;
}

/**
 * Shown while SRU Buddy prepares an answer. It only ever says what is really happening:
 * the agent's current action when the server reports one, otherwise "Thinking". After ten
 * seconds it says the answer is taking longer than usual, so a student does not think the
 * site is broken. (Dec 2026: the server runs on an always-on instance and no longer sleeps,
 * so a long wait is a slow answer, never a server waking up.)
 */
export default function ThinkingIndicator({ activeToolLabel }: Props) {
  const [elapsedSecs, setElapsedSecs] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setElapsedSecs((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  const label = activeToolLabel
    ? activeToolLabel.replace(/[.…]+$/, "")
    : elapsedSecs >= 10
    ? "Still working"
    : "Thinking";

  return (
    <div className="thinking-indicator-wrapper" role="status" aria-live="polite">
      <div className="thinking-active-step-row">
        <span className="step-title-animated">{label}…</span>
        <div className="typing-dots-animated" aria-hidden="true">
          <span></span>
          <span></span>
          <span></span>
        </div>
        {elapsedSecs >= 3 && <span className="thinking-badge-timer">{elapsedSecs}s</span>}
      </div>
      {elapsedSecs >= 10 && !activeToolLabel && (
        <p className="thinking-slow-note">
          This answer is taking longer than usual. Please keep this page open.
        </p>
      )}
      <div className="thinking-progress-track indeterminate" aria-hidden="true">
        <div className="thinking-indeterminate-bar" />
      </div>
    </div>
  );
}
