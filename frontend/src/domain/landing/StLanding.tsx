import EmailCapture from "../../components/blocks/EmailCapture";
import CascadeFigure from "./CascadeFigure";
import type { Lang, LandingContent } from "./content";

interface Props {
  content: LandingContent;
  lang: Lang;
  project: string;
  domain: string;
}

// Pictogrammes inline (pas de dépendance d'icônes) : un par pilier.
const ICONS = [
  // réseau
  <path key="n" d="M5 6h4v4H5zM15 6h4v4h-4zM10 15h4v4h-4zM9 8h6M7 10l4 5M17 10l-4 5" />,
  // ion
  <path key="i" d="M12 4a8 8 0 1 0 0 16a8 8 0 0 0 0-16zM9 12h6M12 9v6" />,
  // évaporation
  <path key="e" d="M8 14c0-2 2-2 2-4s-2-2-2-4M13 14c0-2 2-2 2-4s-2-2-2-4M4 18h16" />,
  // vérifié
  <path key="v" d="M12 3l7 3v5c0 4.5-3 8-7 10c-4-2-7-5.5-7-10V6zM9 12l2 2l4-4" />,
];

const SPANS = ["st-span-3", "st-span-3", "st-span-2", "st-span-4"];

export default function StLanding({ content: c, lang, project, domain }: Props) {
  return (
    <>
      <section className="hero st-hero">
        <div className="st-glow" aria-hidden="true" />
        <div className="st-wrap st-hero-inner">
          <p className="st-badge">
            <span className="st-pulse" aria-hidden="true" />
            {c.hero.badge}
          </p>
          <h1>
            {c.hero.titleLead} <s className="st-strike">{c.hero.titleStrike}</s>{" "}
            <span className="st-gradient">{c.hero.titleAccent}</span>
          </h1>
          <p className="st-subhead">{c.hero.subhead}</p>
          <div className="st-actions">
            <a className="btn st-btn" href="#email-capture">
              {c.hero.ctaPrimary}
            </a>
            <a className="st-btn-ghost" href="#exemple">
              {c.hero.ctaSecondary}
            </a>
          </div>
          <ul className="st-checks">
            {c.hero.checks.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
        <div className="st-wrap st-figure-wrap">
          <CascadeFigure text={c.figure} decimal={lang === "fr" ? "," : "."} />
        </div>
      </section>

      <section className="st-band" aria-label={c.replaces.label}>
        <div className="st-wrap">
          <p className="st-eyebrow">{c.replaces.label}</p>
          <ul className="st-replaces">
            {c.replaces.items.map((item) => (
              <li key={item}>
                <s>{item}</s>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="st-section">
        <div className="st-wrap">
          <div className="st-section-head">
            <h2>{c.pillars.title}</h2>
            <p>{c.pillars.intro}</p>
          </div>
          <div className="st-bento">
            {c.pillars.cards.map((card, i) => (
              <article key={card.title} className={`st-card ${SPANS[i] ?? ""}`}>
                <svg className="st-icon" viewBox="0 0 24 24" aria-hidden="true">
                  {ICONS[i]}
                </svg>
                <h3>{card.title}</h3>
                <p>{card.text}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="st-section st-section--alt">
        <div className="st-wrap st-narrow">
          <h2 className="st-center">{c.steps.title}</h2>
          <ol className="st-steps">
            {c.steps.items.map((step, i) => (
              <li key={step.title}>
                <span className="st-step-num" aria-hidden="true">
                  ({String(i + 1).padStart(2, "0")})
                </span>
                <div>
                  <h3>{step.title}</h3>
                  <p>{step.text}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="st-section" id="exemple">
        <div className="st-wrap st-narrow">
          <h2>{c.example.title}</h2>
          <p className="st-lead">{c.example.intro}</p>
          <div className="st-table-wrap">
            <table className="st-table">
              <thead>
                <tr>
                  <th scope="col" />
                  <th scope="col">{c.example.without}</th>
                  <th scope="col">{c.example.with}</th>
                </tr>
              </thead>
              <tbody>
                {c.example.rows.map((row) => (
                  <tr key={row.label} className={row.without !== row.with ? "st-diff" : undefined}>
                    <th scope="row">{row.label}</th>
                    <td>
                      {row.without} <span className="st-unit">{row.unit}</span>
                    </td>
                    <td>
                      {row.with} <span className="st-unit">{row.unit}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="st-takeaway">{c.example.takeaway}</p>
        </div>
      </section>

      <section className="st-section st-section--alt">
        <div className="st-wrap st-narrow">
          <h2>{c.faq.title}</h2>
          <div className="st-faq">
            {c.faq.items.map((item) => (
              <details key={item.q}>
                <summary>{item.q}</summary>
                <p>{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <div className="st-capture">
        <div className="st-glow st-glow--bottom" aria-hidden="true" />
        <EmailCapture
          block={{ type: "email_capture", ...c.capture }}
          project={project}
          domain={domain}
        />
      </div>
    </>
  );
}
