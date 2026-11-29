// Garde d'architecture côté interface (qcore 2.4, 8.3) : qcore n'importe
// aucun domaine, et un domaine n'importe pas un autre domaine. Seule
// domain/routes.tsx, racine de composition, relie les domaines à qcore.
import { describe, expect, it } from "vitest";

const sources = import.meta.glob("../**/*.{ts,tsx}", { query: "?raw", import: "default", eager: true }) as Record<
  string,
  string
>;

/** Chemin relatif à src/domain. Vite rend "./y.ts" pour qcore/ et "../x/y.ts" pour les autres dossiers. */
function fromDomainRoot(globKey: string): string {
  return globKey.startsWith("./") ? `qcore/${globKey.slice(2)}` : globKey.replace(/^\.\.\//, "");
}

function resolve(fromFile: string, spec: string): string {
  const parts = fromFile.split("/").slice(0, -1);
  for (const seg of spec.split("/")) {
    if (seg === "..") {
      if (parts.length && parts[parts.length - 1] !== "..") parts.pop();
      else parts.push("..");
    }
    else if (seg !== ".") parts.push(seg);
  }
  return parts.join("/");
}

/** Dossier de premier niveau sous src/domain ("" pour un fichier racine ou hors de src/domain). */
function folderOf(path: string): string {
  if (path.startsWith("..")) return "";
  const i = path.indexOf("/");
  return i < 0 ? "" : path.slice(0, i);
}

function imports(code: string): string[] {
  const out: string[] = [];
  const re = /(?:import|export)[^"']*?from\s*["']([^"']+)["']|import\s*\(\s*["']([^"']+)["']\s*\)|import\s+["']([^"']+)["']/g;
  for (const m of code.matchAll(re)) out.push(m[1] ?? m[2] ?? m[3]);
  return out.filter((s) => s.startsWith("."));
}

function violations(): string[] {
  const found: string[] = [];
  for (const [key, code] of Object.entries(sources)) {
    const file = fromDomainRoot(key);
    const own = folderOf(file);
    if (!own) continue; // racines de composition (routes.tsx) et tests racine
    for (const spec of imports(code)) {
      const target = folderOf(resolve(file, spec));
      if (!target || target === own) continue;
      if (own === "qcore" || target !== "qcore") found.push(`${file} importe ${spec}`);
    }
  }
  return found;
}

describe("architecture de l'interface", () => {
  it("voit bien les sources de src/domain", () => {
    const files = Object.keys(sources).map(fromDomainRoot);
    expect(files).toContain("qcore/api.ts");
    expect(files).toContain("routes.tsx");
    expect(Object.keys(sources).length).toBeGreaterThan(10);
  });

  it("qcore n'importe aucun domaine ; un domaine n'importe que lui-même et qcore", () => {
    expect(violations()).toEqual([]);
  });

  it("la règle détecte bien une violation", () => {
    expect(folderOf(resolve("qcore/views/X.tsx", "../../autre/index"))).toBe("autre");
    expect(folderOf(resolve("qcore/X.tsx", "../../api"))).toBe("");
    expect(folderOf(resolve("autre/X.tsx", "../../context/Auth"))).toBe("");
  });
});
