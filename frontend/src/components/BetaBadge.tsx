import { useEffect, useState, type MouseEvent } from "react";
import "./BetaBadge.css";
import { APP_VERSION, APP_VERSION_BASE, IS_BETA } from "../version";

/**
 * The "Beta" chip. Students see only "Beta"; tapping it shows the version number (for support calls and bug
 * reports) and tapping again, or waiting a few seconds, hides it. After release (no "-beta" in the version) the
 * chip is not shown at all.
 *
 * `className` keeps the look of the place it sits in (widget header, site ribbon, sidebar).
 */
const AUTO_HIDE_MS = 6000;

export default function BetaBadge({ className = "" }: { className?: string }) {
  const [showVersion, setShowVersion] = useState(false);

  useEffect(() => {
    if (!showVersion) return;
    const timer = window.setTimeout(() => setShowVersion(false), AUTO_HIDE_MS);
    return () => window.clearTimeout(timer);
  }, [showVersion]);

  if (!IS_BETA) return null;

  const toggle = (event: MouseEvent<HTMLButtonElement>) => {
    event.stopPropagation(); // the chip sits inside headers that react to clicks
    setShowVersion((shown) => !shown);
  };

  return (
    <button
      type="button"
      className={`beta-badge ${className}`.trim()}
      onClick={toggle}
      aria-expanded={showVersion}
      aria-label={showVersion ? `Version ${APP_VERSION}. Tap to hide` : "Beta. Tap to see the version"}
      data-version-shown={showVersion ? "true" : undefined}
    >
      <span className="beta-badge-tag">Beta</span>
      {showVersion && <span className="beta-badge-version"><span className="beta-badge-v">v</span>{APP_VERSION_BASE}</span>}
    </button>
  );
}
