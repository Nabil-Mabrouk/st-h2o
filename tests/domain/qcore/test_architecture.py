"""Garde d'architecture (qcore 8.3) : qcore n'importe aucun domaine, un domaine
n'importe aucun autre domaine."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DOMAIN_DIR = ROOT / "app" / "domain"
IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+(app\.domain\.\w+|\.\.\w+|\.\.\s)", re.MULTILINE)


def domain_packages() -> list[str]:
    return sorted(p.name for p in DOMAIN_DIR.iterdir() if p.is_dir() and (p / "__init__.py").exists())


def imported_domain_packages(package: str) -> dict[str, set[str]]:
    """Paquets de app/domain importés par chaque fichier du paquet `package`."""
    found: dict[str, set[str]] = {}
    for path in (DOMAIN_DIR / package).rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        targets: set[str] = set()
        for m in re.finditer(r"^\s*(?:from|import)\s+app\.domain\.(\w+)", text, re.MULTILINE):
            targets.add(m.group(1))
        for m in re.finditer(r"^\s*from\s+\.\.(\w*)", text, re.MULTILINE):
            # import relatif qui remonte au-dessus du paquet
            targets.add(m.group(1) or "<parent>")
        found[str(path.relative_to(ROOT))] = targets
    return found


def test_qcore_imports_no_domain():
    offenders = {
        f: t for f, t in imported_domain_packages("qcore").items() if t - {"qcore"}
    }
    assert not offenders, f"qcore importe un domaine : {offenders}"


def test_domains_do_not_import_each_other():
    for pkg in domain_packages():
        if pkg == "qcore":
            continue
        offenders = {f: t for f, t in imported_domain_packages(pkg).items() if t - {"qcore", pkg}}
        assert not offenders, f"le domaine {pkg} importe un autre domaine : {offenders}"
