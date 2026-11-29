import type { LandingContent } from "./content";

// Schéma de la ligne de démonstration (cas de référence T2) : bain à 40 g/L,
// deux rinçages à contre-courant, retour pompé de 10 L/h vers le bain.
// Les valeurs affichées sont calculées (docs, §9.4), pas décoratives.
interface Props {
  text: LandingContent["figure"];
  decimal: "," | ".";
}

const TANKS = [
  { x: 40, key: "bath", value: "40", fill: 0.85 },
  { x: 270, key: "rinse1", value: "2.98", fill: 0.45 },
  { x: 500, key: "rinse2", value: "0.208", fill: 0.16 },
] as const;

const W = 170;
const TOP = 120;
const H = 122;

export default function CascadeFigure({ text, decimal }: Props) {
  const fmt = (v: string) => (decimal === "," ? v.replace(".", ",") : v);
  const names = { bath: text.bath, rinse1: text.rinse1, rinse2: text.rinse2 };

  return (
    <figure className="st-window">
      <div className="st-window-bar" aria-hidden="true">
        <span />
        <span />
        <span />
        <code>{text.window}</code>
      </div>
      <div className="st-cascade-scroll">
      <svg
        className="st-cascade"
        viewBox="0 0 720 320"
        role="img"
        aria-label={text.ariaLabel}
      >
        <defs>
          <marker
            id="st-arrow"
            viewBox="0 0 10 10"
            refX="8"
            refY="5"
            markerWidth="7"
            markerHeight="7"
            orient="auto-start-reverse"
          >
            <path d="M0 0 L10 5 L0 10 z" className="st-arrowhead" />
          </marker>
          <linearGradient id="st-liquid" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" className="st-liquid-top" />
            <stop offset="1" className="st-liquid-bottom" />
          </linearGradient>
        </defs>

        {/* Parcours des pièces */}
        <text x="40" y="26" className="st-label st-label--muted">
          {text.parts}
        </text>
        <path d="M40 40 H690" className="st-rail" markerEnd="url(#st-arrow)" />

        {/* Entraînements */}
        <path
          d="M185 116 C 205 78, 275 78, 295 116"
          className="st-flow"
          markerEnd="url(#st-arrow)"
        />
        <text x="240" y="74" className="st-label" textAnchor="middle">
          {fmt(text.drag)}
        </text>
        <path
          d="M415 116 C 435 78, 505 78, 525 116"
          className="st-flow"
          markerEnd="url(#st-arrow)"
        />
        <text x="470" y="74" className="st-label" textAnchor="middle">
          {fmt(text.drag)}
        </text>

        {/* Eau d'appoint */}
        <path d="M645 54 V116" className="st-flow st-flow--water" markerEnd="url(#st-arrow)" />
        <text x="636" y="74" className="st-label st-label--water" textAnchor="end">
          {text.water}
        </text>

        {/* Bacs */}
        {TANKS.map((t) => (
          <g key={t.key}>
            <rect
              x={t.x + 6}
              y={TOP + 22}
              width={W - 12}
              height={H - 28}
              rx="4"
              fill="url(#st-liquid)"
              opacity={t.fill}
            />
            <rect x={t.x} y={TOP} width={W} height={H} rx="8" className="st-tank" />
            <text x={t.x + W / 2} y={TOP + 56} className="st-tank-name" textAnchor="middle">
              {names[t.key]}
            </text>
            <text x={t.x + W / 2} y={TOP + 92} className="st-tank-value" textAnchor="middle">
              {fmt(t.value)}
              <tspan className="st-tank-unit"> g/L</tspan>
            </text>
          </g>
        ))}

        {/* Surverse rinçage 2 → rinçage 1 */}
        <path d="M500 150 H442" className="st-flow" markerEnd="url(#st-arrow)" />
        <text x="470" y="176" className="st-label st-label--small" textAnchor="middle">
          {text.overflow.split(" ")[0]}
        </text>
        <text x="470" y="190" className="st-label st-label--small" textAnchor="middle">
          {text.overflow.split(" ").slice(1).join(" ")}
        </text>

        {/* Retour pompé rinçage 1 → bain */}
        <path d="M300 244 V274 H125 V246" className="st-flow st-flow--return" markerEnd="url(#st-arrow)" />
        <text x="212" y="294" className="st-label st-label--return" textAnchor="middle">
          {text.pumped}
        </text>

        {/* Rejet vers la station */}
        <path d="M385 244 V302" className="st-flow st-flow--out" markerEnd="url(#st-arrow)" />
        <text x="396" y="296" className="st-label st-label--out">
          {text.station}
        </text>
      </svg>
      </div>
      <figcaption>{text.caption}</figcaption>
    </figure>
  );
}
