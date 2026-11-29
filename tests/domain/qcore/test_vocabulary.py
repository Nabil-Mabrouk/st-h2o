"""Garde de vocabulaire (qcore 1.6, 8.3) : aucun terme d'un lexique de domaine
dans le code ni la documentation de qcore."""

import importlib
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOMAIN_DIR = ROOT / "app" / "domain"
QCORE_PATHS = [DOMAIN_DIR / "qcore", ROOT / "frontend" / "src" / "domain" / "qcore", ROOT / "docs" / "qcore"]
EXTENSIONS = {".py", ".ts", ".tsx", ".css", ".md"}


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def term_pattern(term: str) -> re.Pattern[str]:
    """Mot entier, singulier ou pluriel (+s, +x), sans casse ni accents."""
    return re.compile(r"(?<![\w])" + re.escape(_fold(term)) + r"(?:s|x)?(?![\w])")


def find_violations(paths: list[Path], lexicon: list[str]) -> list[str]:
    patterns = [(t, term_pattern(t)) for t in lexicon]
    found = []
    for base in paths:
        if not base.exists():
            continue
        files = [base] if base.is_file() else [p for p in base.rglob("*") if p.suffix in EXTENSIONS]
        for path in files:
            for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                folded = _fold(line)
                for term, pat in patterns:
                    if pat.search(folded):
                        found.append(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}:{no} « {term} »")
    return found


def domain_lexicons() -> dict[str, list[str]]:
    """Lexique de chaque domaine réel : app/domain/<domaine>/lexicon.py (LEXICON)."""
    out = {}
    for pkg in sorted(p for p in DOMAIN_DIR.iterdir() if p.is_dir() and p.name != "qcore"):
        if (pkg / "lexicon.py").exists():
            mod = importlib.import_module(f"app.domain.{pkg.name}.lexicon")
            out[pkg.name] = list(mod.LEXICON)
    return out


def test_detector_finds_planted_terms(tmp_path):
    f = tmp_path / "x.md"
    f.write_text("Une ligne neutre.\nLes ZORGLUBS sont là.\nUn zorglubien n'en est pas un.\nÉVAPORATION\n", encoding="utf-8")
    hits = find_violations([tmp_path], ["zorglub", "évaporation"])
    assert len(hits) == 2
    assert any(":2 " in h for h in hits) and any(":4 " in h for h in hits)


def test_qcore_uses_no_domain_vocabulary():
    for domain, lexicon in domain_lexicons().items():
        hits = find_violations(QCORE_PATHS, lexicon)
        assert not hits, f"termes du domaine {domain} dans qcore :\n" + "\n".join(hits)
