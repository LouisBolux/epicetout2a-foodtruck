#!/usr/bin/env python3
"""Lisibilité rendue : taille de texte ≥ 15 px et contraste WCAG AA, sur les 9 pages, en 375 et 1280 px.

Lancer : uv run --no-project --with playwright python _tools/test-lisibilite.py

Pour chaque élément qui porte du texte visible : taille réellement affichée (SVG compris,
mise à l'échelle incluse) et contraste entre sa couleur (opacité comprise) et le premier
fond opaque de ses ancêtres. 4,5:1, ou 3:1 au-dessus de 24 px (18,66 px en gras).
Ignoré : texte masqué (lecteur d'écran seul), éléments aria-hidden, texte posé sur une image
(pas de fond uni à mesurer).
"""
import os
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from importlib import import_module

serve = import_module("test-sticky").serve

PAGES = [
    "index.html",
    "mariage-corse-du-sud.html",
    "seminaire-evenement-entreprise-corse.html",
    "anniversaire-fete-privee-corse.html",
    "location-foodtruck-corse.html",
    "prix-foodtruck-privatisation-corse.html",
    "zones-intervention-corse-du-sud.html",
    "confidentialite.html",
    "mentions-legales.html",
    "404.html",
]

AUDIT = r"""() => {
  const rgba = s => { const m = s.match(/[\d.]+/g) || [0,0,0,0]; return m.length < 4 ? [...m.map(Number), 1] : m.map(Number); };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126*f(c[0]) + 0.7152*f(c[1]) + 0.0722*f(c[2]); };
  const mix = (top, a, bot) => top.slice(0, 3).map((v, i) => v * a + bot[i] * (1 - a));
  const label = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).join('.') : '');
  const out = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const text = node.textContent.trim();
    if (!text) continue;
    const el = node.parentElement;
    if (!el || seen.has(el) || el.closest('script, style, noscript, [aria-hidden="true"], .rgpd-banner')) continue;
    seen.add(el);
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (r.width <= 1 || r.height <= 1 || cs.visibility === 'hidden' || !el.checkVisibility({opacityProperty: true})) continue;
    let size = parseFloat(cs.fontSize);
    if (el instanceof SVGElement) size *= el.ownerSVGElement ? Math.hypot(el.ownerSVGElement.getScreenCTM().a, el.ownerSVGElement.getScreenCTM().b) : 1;
    const weight = parseInt(cs.fontWeight, 10);
    // Fond : premier ancêtre opaque ; une image en route rend la mesure impossible.
    let bg = null, overImage = false, alpha = 1;
    for (let a = el; a; a = a.parentElement) {
      const s = getComputedStyle(a);
      alpha *= parseFloat(s.opacity);
      if (s.backgroundImage !== 'none' && !s.backgroundImage.startsWith('linear-gradient')) { overImage = true; break; }
      const c = rgba(s.backgroundColor);
      if (c[3] >= 0.99) { bg = c; break; }
    }
    if (overImage) continue;
    if (!bg) bg = [255, 255, 255, 1];
    const fg = rgba(cs.color);
    const shown = mix(fg, fg[3] * alpha, bg);
    const L = [lum(shown), lum(bg)].sort((x, y) => y - x);
    const ratio = (L[0] + 0.05) / (L[1] + 0.05);
    const large = size >= 24 || (size >= 18.66 && weight >= 600);
    const need = large ? 3 : 4.5;
    if (size < 14.95) out.push(`${label(el)} « ${text.slice(0, 40)} » : ${size.toFixed(1)} px (15 min)`);
    if (ratio < need) out.push(`${label(el)} « ${text.slice(0, 40)} » : contraste ${ratio.toFixed(2)} (${need} min)`);
  }
  return out;
}"""


def main():
    server = serve()
    base = f"http://127.0.0.1:{server.server_port}/"
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height, mobile in ((375, 812, True), (1280, 900, False)):
            ctx = browser.new_context(viewport={"width": width, "height": height}, is_mobile=mobile)
            page = ctx.new_page()
            for name in PAGES:
                page.goto(base + name, wait_until="load")
                page.evaluate("document.fonts.ready")
                page.wait_for_timeout(600)  # fin des transitions (barre d'appel en fondu)
                # Ouvrir les accordéons pour mesurer aussi les réponses.
                page.evaluate("document.querySelectorAll('.faq-item, .offre, details').forEach(e => { e.classList.add('open'); if (e.tagName === 'DETAILS') e.open = true; })")
                for line in page.evaluate(AUDIT):
                    failures.append(f"{name} @ {width}px : {line}")
            ctx.close()
        browser.close()
    server.shutdown()
    for f in failures:
        print("ÉCHEC", f)
    print("OK" if not failures else f"{len(failures)} échec(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
