#!/usr/bin/env python3
"""Test de la barre d'appel mobile (.sticky-cta) sur les 7 pages, en 375 × 812.

Lancer : uv run --no-project --with playwright python _tools/test-sticky.py
(Chromium installé une fois : uv run --no-project --with playwright playwright install chromium)

À chaque hauteur de défilement, compare l'état de la barre à un oracle indépendant :
la barre doit être masquée si, et seulement si, une cible (héros, boutons en-page,
formulaire) est visible au-dessus de la barre (80 px). Liste des cibles recopiée
volontairement : si quelqu'un retire « #devis » du JS, le test le voit.
"""
import functools
import http.server
import os
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = [
    "index.html",
    "mariage-corse-du-sud.html",
    "seminaire-evenement-entreprise-corse.html",
    "anniversaire-fete-privee-corse.html",
    "location-foodtruck-corse.html",
    "prix-foodtruck-privatisation-corse.html",
    "zones-intervention-corse-du-sud.html",
]
TARGETS = (".hero-daily, .sub-hero, .path.dark .btn, .cta-inline:not(.consent-load-btn), "
           ".cta-offres, .cta-box, #contact, #devis")
BAR_HEIGHT = 80

EXPECTED = """([sel, bar]) => {
  const bottom = innerHeight - bar;
  return [...document.querySelectorAll(sel)].some(el => {
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < bottom;
  });
}"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    server = serve()
    base = f"http://127.0.0.1:{server.server_port}/"
    failures = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
        page = ctx.new_page()
        for name in PAGES:
            page.goto(base + name, wait_until="load")
            if name == PAGES[0]:
                # Bandeau ouvert : défiler jusqu'à la zone où la barre serait visible.
                y = 0
                while page.evaluate("document.querySelector('.sticky-cta').classList.contains('hidden-cta')") and y < 20000:
                    y += 200
                    page.evaluate(f"window.scrollTo(0, {y})")
                    page.wait_for_timeout(250)
                page.wait_for_timeout(500)  # transition de la barre (0,35 s)
                # Bandeau ouvert : la barre s'efface (elle couvrirait 40 % d'un petit écran avec lui)
                # et le bandeau reste seul, collé en bas.
                state = page.evaluate("""() => [getComputedStyle(document.querySelector('.sticky-cta')).visibility,
                  innerHeight - document.querySelector('.rgpd-banner').getBoundingClientRect().bottom]""")
                if state[0] != "hidden":
                    failures.append(f"{name} : barre d'appel visible sous le bandeau cookies ouvert")
                if abs(state[1]) > 1:
                    failures.append(f"{name} : bandeau cookies à {state[1]:.0f} px du bas")
                print(f"{name} : bandeau ouvert, barre masquée ({state[0]}), bandeau à {state[1]:.0f} px du bas")
                page.evaluate("window.scrollTo(0, 0)")
            # Le bandeau est retiré du DOM (pas refusé) : il masquerait la barre pendant les mesures.
            page.evaluate("document.querySelector('.rgpd-banner')?.remove()")
            # Barre ≤ 66 px : la réserve de 80 px (pied de page, scroll-padding) la couvre (libellés sur 2 lignes)
            bar_h = page.evaluate("document.querySelector('.sticky-cta').getBoundingClientRect().height")
            if bar_h > 66:
                failures.append(f"{name} : barre d'appel de {bar_h:.1f} px (66 px max)")
            height = page.evaluate("document.documentElement.scrollHeight")
            seen = {True: 0, False: 0}
            y = 0
            while y < height:
                page.evaluate(f"window.scrollTo(0, {y})")
                page.wait_for_timeout(250)
                expected = page.evaluate(EXPECTED, [TARGETS, BAR_HEIGHT])
                hidden = page.evaluate("document.querySelector('.sticky-cta').classList.contains('hidden-cta')")
                seen[hidden] += 1
                if hidden != expected:
                    failures.append(f"{name} @ {y}px : barre {'masquée' if hidden else 'visible'}, attendu {'masquée' if expected else 'visible'}")
                y += 100  # 400 px sautait la fenêtre « barre visible » (~150 px) de la page prix
            if not seen[True] or not seen[False]:
                failures.append(f"{name} : la barre n'a jamais changé d'état ({seen})")
            print(f"{name} : {seen[False]} positions barre visible, {seen[True]} masquée")
        browser.close()
    server.shutdown()
    for f in failures:
        print("ÉCHEC", f)
    print("OK" if not failures else f"{len(failures)} échec(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
