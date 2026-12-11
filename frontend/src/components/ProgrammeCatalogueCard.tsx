import { useState } from "react";
import "./ProgrammeCatalogueCard.css";

type Programme = { key: string; name: string };
type Area = { label: string; programs: Programme[] };

// Up to this many programmes, every area starts open; above it only the first area does, so a long UG list stays
// short on a phone and the student opens the area they care about.
const OPEN_ALL_UP_TO = 8;

/**
 * Every programme of one study level (UG or PG), grouped by area of study (backend: build_programme_catalogue_card).
 * A tap sends the programme's official name; the chat then asks what to explore about it. The level switch sends
 * "View UG programmes" / "View PG programmes", which shows this same card for the other level.
 */
export function ProgrammeCatalogueCard({ card, onSelect }: { card: any; onSelect?: (text: string) => void }) {
  const areas: Area[] = Array.isArray(card?.groups) ? card.groups : [];
  const total = areas.reduce((n, a) => n + (a.programs?.length || 0), 0);
  const [open, setOpen] = useState<Set<number>>(
    () => new Set(total <= OPEN_ALL_UP_TO ? areas.map((_, i) => i) : [0])
  );
  const [picked, setPicked] = useState<string | null>(null);
  const level = card?.level === "pg" ? "pg" : "ug";
  const idBase = `prog-cat-${level}`;

  const toggle = (i: number) =>
    setOpen((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i);
      else next.add(i);
      return next;
    });

  const pick = (p: Programme) => {
    setPicked(p.key);
    onSelect?.(p.name);
  };

  return (
    <div className="rich-card counsellor-card programme-catalogue-card">
      <div className="counsellor-card-header">
        <span className="card-badge counsellor-step-badge">
          Explore Programmes{card?.academic_year ? ` · ${card.academic_year}` : ""}
        </span>
        <h4 className="card-title counsellor-title">{card?.title}</h4>
        {card?.subtitle && <p className="card-subtitle counsellor-subtitle">{card.subtitle}</p>}
      </div>

      {card?.switch?.message && (
        <div className="programme-level-switch" role="group" aria-label="Study level">
          {(["ug", "pg"] as const).map((lv) => {
            const active = lv === level;
            const label = lv === "ug" ? "Undergraduate (UG)" : "Postgraduate (PG)";
            return (
              <button
                key={lv}
                type="button"
                className={`programme-level-btn${active ? " is-active" : ""}`}
                aria-pressed={active}
                disabled={active}
                onClick={() => !active && onSelect?.(card.switch.message)}
              >
                {label}
              </button>
            );
          })}
        </div>
      )}

      <div className="programme-areas">
        {areas.map((area, i) => {
          const isOpen = open.has(i);
          const panelId = `${idBase}-${i}`;
          return (
            <section key={area.label} className={`programme-area${isOpen ? " is-open" : ""}`}>
              <button
                type="button"
                className="programme-area-head"
                aria-expanded={isOpen}
                aria-controls={panelId}
                onClick={() => toggle(i)}
              >
                <span className="programme-area-label">{area.label}</span>
                <span className="programme-area-count">{area.programs.length}</span>
                <span className="programme-area-chevron" aria-hidden="true" />
              </button>
              {isOpen && (
                <ul className="programme-list" id={panelId}>
                  {area.programs.map((p) => (
                    <li key={p.key}>
                      <button
                        type="button"
                        className={`programme-btn${picked === p.key ? " selected" : ""}`}
                        aria-pressed={picked === p.key}
                        onClick={() => pick(p)}
                      >
                        <span className="programme-btn-name">{p.name}</span>
                        <span className="programme-btn-arrow" aria-hidden="true">
                          {picked === p.key ? "✓" : "›"}
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          );
        })}
      </div>
    </div>
  );
}
