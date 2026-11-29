// Contenu de la landing st-h2o (FR/EN). Source unique des textes de la page
// d'accueil : Landing.tsx n'utilise plus landing-manifest.json que pour
// project/domain/skin. Les chiffres de l'exemple sont ceux du cas de
// référence T2/T3 (docs/domaines/traitement-de-surface/11-tests-et-cas-de-
// reference.md) : ils doivent rester recalculables à la main.

export type Lang = "fr" | "en";

export interface LandingContent {
  hero: {
    badge: string;
    titleLead: string;
    titleStrike: string;
    titleAccent: string;
    subhead: string;
    ctaPrimary: string;
    ctaSecondary: string;
    checks: string[];
  };
  figure: {
    window: string;
    caption: string;
    parts: string;
    bath: string;
    rinse1: string;
    rinse2: string;
    water: string;
    overflow: string;
    drag: string;
    station: string;
    pumped: string;
    ariaLabel: string;
  };
  replaces: { label: string; items: string[] };
  pillars: {
    title: string;
    intro: string;
    cards: { title: string; text: string }[];
  };
  steps: { title: string; items: { title: string; text: string }[] };
  example: {
    title: string;
    intro: string;
    without: string;
    with: string;
    rows: { label: string; without: string; with: string; unit: string }[];
    takeaway: string;
  };
  faq: { title: string; items: { q: string; a: string }[] };
  capture: {
    headline: string;
    subhead: string;
    cta: string;
    field_placeholder: string;
    legal_note: string;
  };
}

export const CONTENT: Record<Lang, LandingContent> = {
  fr: {
    hero: {
      badge: "Bêta privée · pour les ingénieurs procédé",
      titleLead: "Le bilan eau et chimie de vos lignes, sans le",
      titleStrike: ".xls",
      titleAccent: "chaos.",
      subhead:
        "Décrivez vos bains, vos rinçages et vos gammes. st-h2o résout le réseau complet — débits, concentrations ion par ion, demande en réactifs, charges vers la station — et affiche chaque hypothèse.",
      ctaPrimary: "Rejoindre la bêta",
      ctaSecondary: "Voir un exemple calculé",
      checks: ["Ion par ion", "Unités explicites", "Hypothèses tracées"],
    },
    figure: {
      window: "st-h2o · ligne de démonstration",
      caption:
        "Exemple calculé : double rinçage à contre-courant, avec retour de l'eau du premier rinçage vers le bain. Valeurs recalculables à la main.",
      parts: "Pièces · 50 m²/h · 0,3 L/m²",
      bath: "Bain · Cl⁻",
      rinse1: "Rinçage 1",
      rinse2: "Rinçage 2",
      water: "Eau 200 L/h",
      overflow: "surverse 200 L/h",
      drag: "15 L/h",
      station: "station · 190 L/h · 567 g/h",
      pumped: "retour pompé 10 L/h",
      ariaLabel:
        "Schéma d'une ligne : un bain à 40 g/L de chlorures, puis deux rinçages en cascade à contre-courant. Le rinçage 1 est à 2,98 g/L, le rinçage 2 à 0,208 g/L. 190 L/h partent vers la station avec 567 g/h de chlorures ; 10 L/h retournent vers le bain.",
    },
    replaces: {
      label: "Ce que vous laissez derrière vous",
      items: [
        "Formules de dilution recopiées",
        "Classeurs dupliqués d'une ligne à l'autre",
        "Hypothèses invisibles",
        "Résultats qu'on ne sait plus refaire",
      ],
    },
    pillars: {
      title: "De l'arithmétique de cellules à un vrai bilan matière.",
      intro:
        "Votre ligne n'est plus une grille de cellules mais un réseau d'équipements reliés par des flux. Le calcul suit la physique, et vous montre comment il y arrive.",
      cards: [
        {
          title: "Le réseau résolu d'un bloc",
          text: "Cascades à contre-courant, retours vers les bains, plusieurs gammes dans les mêmes rinçages : toutes les équations sont résolues ensemble, pas cellule par cellule.",
        },
        {
          title: "Ion par ion, pas produit par produit",
          text: "Vos produits commerciaux sont convertis en espèces à partir de leur pureté, de leur densité et de leur masse molaire. La demande en réactif de chaque bain en découle.",
        },
        {
          title: "Évaporation estimée",
          text: "Dimensions, températures, ventilation : l'évaporation de chaque cuve est calculée, et remplacée par vos mesures quand vous en avez.",
        },
        {
          title: "Aucun chiffre inventé",
          text: "Une donnée manque ? Le calcul le dit plutôt que de renvoyer un zéro trompeur. Une entrée change ? L'ancien résultat est marqué périmé.",
        },
      ],
    },
    steps: {
      title: "Comment ça marche",
      items: [
        {
          title: "Décrivez la ligne",
          text: "Les bacs dans leur ordre physique, les sources d'eau, les réseaux d'effluents, les surverses et les pompages.",
        },
        {
          title: "Définissez les gammes",
          text: "Cadence en m²/h, entraînement en L/m², parcours des pièces. Un même bac peut servir plusieurs fois.",
        },
        {
          title: "Lisez le bilan",
          text: "Concentration de chaque rinçage, demande chimique des bains, débits et charges par réseau — avec les hypothèses appliquées.",
        },
      ],
    },
    example: {
      title: "Un résultat que vous pouvez vérifier",
      intro:
        "La ligne du schéma, calculée deux fois : sans puis avec le retour de 10 L/h du premier rinçage vers le bain pour compenser son évaporation.",
      without: "Sans retour",
      with: "Avec retour",
      rows: [
        { label: "Rinçage 1 (Cl⁻)", without: "2,98", with: "2,98", unit: "g/L" },
        { label: "Rinçage 2 (Cl⁻)", without: "0,208", with: "0,208", unit: "g/L" },
        { label: "Charge vers la station", without: "597", with: "567", unit: "g/h" },
        { label: "Réactif à apporter au bain", without: "600", with: "570", unit: "g/h" },
      ],
      takeaway:
        "Le retour ne change pas la qualité des rinçages. Il réduit du même montant — 29,8 g/h — la charge envoyée à la station et la consommation de réactif. Le genre de conclusion qu'un tableur ne montre pas.",
    },
    faq: {
      title: "Questions fréquentes",
      items: [
        {
          q: "st-h2o remplace-t-il une étude réglementaire ?",
          a: "Non. Il calcule des bilans à partir de vos données et de ses hypothèses, affichées avec chaque résultat. Il aide à décider ; il ne certifie pas.",
        },
        {
          q: "Faut-il saisir l'évaporation de chaque cuve ?",
          a: "Non. Elle est estimée à partir des dimensions, des températures et de la ventilation. Une valeur mesurée la remplace dès que vous l'avez.",
        },
        {
          q: "Que se passe-t-il si une donnée manque ?",
          a: "Le calcul indique laquelle et où la saisir. Il ne complète jamais une donnée absente par une valeur par défaut silencieuse.",
        },
        {
          q: "Quand pourrai-je l'essayer ?",
          a: "La bêta privée ouvre par petits groupes. Laissez votre e-mail : nous vous écrivons dès qu'une place est disponible.",
        },
      ],
    },
    capture: {
      headline: "Rejoignez la bêta privée",
      subhead:
        "Nous ouvrons l'accès par petits groupes d'ingénieurs procédé et de responsables d'atelier.",
      cta: "Demander un accès",
      field_placeholder: "vous@entreprise.com",
      legal_note: "Votre adresse sert uniquement à vous prévenir de l'ouverture de la bêta.",
    },
  },
  en: {
    hero: {
      badge: "Private beta · for process engineers",
      titleLead: "Water and chemistry balances for your lines, without the",
      titleStrike: ".xls",
      titleAccent: "chaos.",
      subhead:
        "Describe your baths, rinses and routings. st-h2o solves the whole network — flows, ion-by-ion concentrations, reagent demand, loads to treatment — and shows every assumption.",
      ctaPrimary: "Join the beta",
      ctaSecondary: "See a worked example",
      checks: ["Ion by ion", "Explicit units", "Traceable assumptions"],
    },
    figure: {
      window: "st-h2o · demo line",
      caption:
        "Worked example: two counter-current rinses, with water from the first rinse pumped back to the bath. Values can be checked by hand.",
      parts: "Parts · 50 m²/h · 0.3 L/m²",
      bath: "Bath · Cl⁻",
      rinse1: "Rinse 1",
      rinse2: "Rinse 2",
      water: "Water 200 L/h",
      overflow: "overflow 200 L/h",
      drag: "15 L/h",
      station: "treatment · 190 L/h · 567 g/h",
      pumped: "pumped back 10 L/h",
      ariaLabel:
        "Diagram of a line: a bath at 40 g/L chloride, then two counter-current rinses. Rinse 1 is at 2.98 g/L, rinse 2 at 0.208 g/L. 190 L/h go to treatment carrying 567 g/h of chloride; 10 L/h are pumped back to the bath.",
    },
    replaces: {
      label: "What you leave behind",
      items: [
        "Copy-pasted dilution formulas",
        "Workbooks duplicated line after line",
        "Invisible assumptions",
        "Results nobody can reproduce",
      ],
    },
    pillars: {
      title: "From spreadsheet arithmetic to a real mass balance.",
      intro:
        "Your line is no longer a grid of cells but a network of equipment connected by flows. The calculation follows the physics, and shows you how it gets there.",
      cards: [
        {
          title: "The whole network, solved at once",
          text: "Counter-current cascades, returns to baths, several routings through the same rinses: all equations are solved together, not cell by cell.",
        },
        {
          title: "Ion by ion, not product by product",
          text: "Commercial products are converted into species from their purity, density and molar mass. Each bath's reagent demand follows.",
        },
        {
          title: "Estimated evaporation",
          text: "Dimensions, temperatures, ventilation: each tank's evaporation is calculated, and replaced by your measurements when you have them.",
        },
        {
          title: "No invented numbers",
          text: "Missing data? The calculation says so instead of returning a misleading zero. An input changes? The previous result is flagged as stale.",
        },
      ],
    },
    steps: {
      title: "How it works",
      items: [
        {
          title: "Describe the line",
          text: "Tanks in their physical order, water sources, effluent networks, overflows and pumps.",
        },
        {
          title: "Define the routings",
          text: "Rate in m²/h, drag-out in L/m², the parts' path. The same tank can be used more than once.",
        },
        {
          title: "Read the balance",
          text: "Concentration in every rinse, chemical demand of each bath, flows and loads per network — with the assumptions applied.",
        },
      ],
    },
    example: {
      title: "A result you can check",
      intro:
        "The line from the diagram, calculated twice: without, then with 10 L/h pumped from the first rinse back to the bath to make up its evaporation.",
      without: "No return",
      with: "With return",
      rows: [
        { label: "Rinse 1 (Cl⁻)", without: "2.98", with: "2.98", unit: "g/L" },
        { label: "Rinse 2 (Cl⁻)", without: "0.208", with: "0.208", unit: "g/L" },
        { label: "Load to treatment", without: "597", with: "567", unit: "g/h" },
        { label: "Reagent to add to the bath", without: "600", with: "570", unit: "g/h" },
      ],
      takeaway:
        "The return does not change rinse quality. It cuts the load sent to treatment and the reagent consumption by the same amount — 29.8 g/h. The kind of insight a spreadsheet does not show.",
    },
    faq: {
      title: "Frequently asked questions",
      items: [
        {
          q: "Does st-h2o replace a regulatory study?",
          a: "No. It calculates balances from your data and its assumptions, shown with every result. It supports decisions; it does not certify them.",
        },
        {
          q: "Do I have to enter every tank's evaporation?",
          a: "No. It is estimated from dimensions, temperatures and ventilation. A measured value replaces it as soon as you have one.",
        },
        {
          q: "What if some data is missing?",
          a: "The calculation tells you which value and where to enter it. It never fills a gap with a silent default.",
        },
        {
          q: "When can I try it?",
          a: "The private beta opens in small groups. Leave your email and we will write as soon as a seat is available.",
        },
      ],
    },
    capture: {
      headline: "Join the private beta",
      subhead: "Access opens in small groups of process engineers and plant managers.",
      cta: "Request access",
      field_placeholder: "you@company.com",
      legal_note: "Your address is only used to tell you when the beta opens.",
    },
  },
};

export function langOf(language: string | undefined): Lang {
  return language?.toLowerCase().startsWith("en") ? "en" : "fr";
}
