import { useState } from "react";
import "./ProgrammeCatalogueCard.css";

type Programme = { key: string; name: string; label?: string; message?: string };
type Area = { label: string; programs: Programme[] };

/**
 * Every programme of one study level (UG or PG) as simple buttons under small area headings
 * (backend: build_programme_catalogue_card). Nothing to open or close: every programme is visible at once.
 * A button shows the programme's short name ("B.Tech CSE", "BBA") and a tap sends it; the chat then gives that
 * programme's overview and asks what to explore next. The level switch sends "View UG programmes" /
 * "View PG programmes", which shows this same card for the other level.
 */
export function ProgrammeCatalogueCard({ card, onSelect }: { card: any; onSelect?: (text: string) => void }) {
  const areas: Area[] = Array.isArray(card?.groups) ? card.groups : [];
  const [picked, setPicked] = useState<string | null>(null);
  const level = card?.level === "pg" ? "pg" : "ug";
  const idBase = `prog-cat-${level}`;

  const pick = (p: Programme) => {
    setPicked(p.key);
    // Cards saved in older chats have no short label: their official name is sent as before.
    onSelect?.(p.message || p.label || p.name);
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
            return (
              <button
                key={lv}
                type="button"
                className={`programme-level-btn${active ? " is-active" : ""}`}
                aria-pressed={active}
                aria-label={lv === "ug" ? "Undergraduate (UG)" : "Postgraduate (PG)"}
                disabled={active}
                onClick={() => !active && onSelect?.(card.switch.message)}
              >
                {lv === "ug" ? "UG" : "PG"}
              </button>
            );
          })}
        </div>
      )}

      <div className="programme-areas">
        {areas.map((area, i) => (
          <section key={area.label} className="programme-area" aria-labelledby={`${idBase}-${i}`}>
            <h5 className="programme-area-label" id={`${idBase}-${i}`}>
              {area.label}
            </h5>
            <ul className="programme-list">
              {area.programs.map((p) => {
                const isPicked = picked === p.key;
                return (
                  <li key={p.key}>
                    <button
                      type="button"
                      className={`programme-btn${isPicked ? " selected" : ""}`}
                      aria-pressed={isPicked}
                      title={p.label && p.label !== p.name ? p.name : undefined}
                      onClick={() => pick(p)}
                    >
                      {p.label || p.name}
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
