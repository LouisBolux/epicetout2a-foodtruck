#!/usr/bin/env python3
"""Tests du consentement par service et du menu au clavier (revue vague 2, I5-I7, I11), et FAQ accessible (I12).

Lancer : uv run --no-project --with playwright python _tools/test-consent.py

Toute requête hors du serveur local est bloquée : aucun service Google n'est
réellement appelé, on vérifie seulement si le JS pose le src des iframes.
Chaque cas part d'un contexte neuf (localStorage vide ou pré-rempli).
"""
import functools
import http.server
import json
import os
import sys
import threading
import time

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY_MS = 24 * 3600 * 1000

FRAMES = """() => Object.fromEntries([...document.querySelectorAll('[data-consent-frame]')]
  .map(w => [w.dataset.consentFrame, !!w.querySelector('iframe')?.getAttribute('src')]))"""
BANNER_OPEN = "!!document.querySelector('.rgpd-banner:not(.hidden)')"
CONSENT = "JSON.parse(localStorage.getItem('consent'))"


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def main():
    server = serve()
    base = f"http://127.0.0.1:{server.server_port}/"
    failures = []

    def check(name, ok, detail=""):
        print(("OK    " if ok else "ÉCHEC ") + name + (f" ({detail})" if detail else ""))
        if not ok:
            failures.append(name)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        def new_page(storage=None, width=1280):
            ctx = browser.new_context(viewport={"width": width, "height": 800})
            ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
            if storage:
                ctx.add_init_script(f"Object.entries({json.dumps(storage)}).forEach(([k, v]) => localStorage.setItem(k, v))")
            page = ctx.new_page()
            page.goto(base + "index.html", wait_until="load")
            return page

        # I5 : un clic sur une porte n'accepte que ce service
        page = new_page()
        page.click("[data-consent-frame='forms'] [data-consent-load]")
        frames, consent = page.evaluate(FRAMES), page.evaluate(CONSENT)
        check("I5 porte formulaire : le formulaire se charge", frames.get("forms"), frames)
        check("I5 porte formulaire : la carte ne se charge pas", not frames.get("maps"), frames)
        check("I5 porte formulaire : consent.maps n'est pas accordé", consent.get("forms") and not consent.get("maps"), consent)
        page.context.close()

        # I6 : expiration à 13 mois et ancienne clé rgpd_ok
        now = int(time.time() * 1000)
        cases = [
            ("I6 accord de 396 jours : expiré", {"consent": json.dumps({"forms": True, "maps": True, "t": now - 396 * DAY_MS})}, True),
            ("I6 accord de 30 jours : valide", {"consent": json.dumps({"forms": True, "maps": True, "t": now - 30 * DAY_MS})}, False),
            ("I6 ancienne clé rgpd_ok seule : ignorée", {"rgpd_ok": "1"}, True),
        ]
        for name, storage, expect_banner in cases:
            page = new_page(storage)
            banner, frames = page.evaluate(BANNER_OPEN), page.evaluate(FRAMES)
            loaded = all(frames.values()) if not expect_banner else not any(frames.values())
            check(name, banner == expect_banner and loaded, f"bandeau={banner}, iframes={frames}")
            page.context.close()

        # I7 : refus après accord, via « Gérer mes cookies »
        page = new_page()
        page.click(".rgpd-accept")
        check("I7 accepter charge les deux services", all(page.evaluate(FRAMES).values()))
        page.locator("[onclick^='manageCookies']").first.click()
        focus_in_banner = page.evaluate("!!document.activeElement.closest('.rgpd-banner')")
        check("I7 « Gérer mes cookies » met le focus dans le bandeau", focus_in_banner)
        with page.expect_navigation(wait_until="load"):
            page.click(".rgpd-refuse")
        frames, consent, banner = page.evaluate(FRAMES), page.evaluate(CONSENT), page.evaluate(BANNER_OPEN)
        check("I7 refus : aucune iframe chargée après rechargement", not any(frames.values()), frames)
        check("I7 refus : consent.forms vaut false", consent.get("forms") is False, consent)
        check("I7 refus : bandeau fermé", not banner)
        page.context.close()

        # I11 : Échap ferme le menu mobile et rend le focus au burger
        page = new_page({"consent": json.dumps({"forms": False, "maps": False, "t": now})}, width=375)
        page.click(".nav-burger")
        check("I11 le burger ouvre le menu", page.evaluate("document.getElementById('navMobile').classList.contains('open')"))
        page.keyboard.press("Escape")
        state = page.evaluate("""() => { const b = document.querySelector('.nav-burger');
          return [document.getElementById('navMobile').classList.contains('open'), b.getAttribute('aria-expanded'), document.activeElement === b]; }""")
        check("I11 Échap ferme le menu, aria-expanded=false, focus sur le burger", state == [False, "false", True], state)
        page.context.close()

        # I12 : FAQ de l'accueil, état annoncé et réponses fermées hors du clavier
        page = new_page({"consent": json.dumps({"forms": False, "maps": False, "t": now})})
        FAQ = """() => [...document.querySelectorAll('.faq-item')].map(i => [
          i.querySelector('.faq-q').getAttribute('aria-expanded'), i.querySelector('.faq-a').inert,
          document.getElementById(i.querySelector('.faq-q').getAttribute('aria-controls')) === i.querySelector('.faq-a')])"""
        state = page.evaluate(FAQ)
        check("I12 FAQ fermée : aria-expanded=false, réponses inertes, aria-controls juste",
              bool(state) and all(s == ["false", True, True] for s in state), state[:2])
        page.locator(".faq-q").first.click()
        state = page.evaluate(FAQ)
        check("I12 FAQ : la 1re question ouverte est annoncée et lisible, les autres restent fermées",
              state[0][:2] == ["true", False] and all(s[:2] == ["false", True] for s in state[1:]), state[:2])
        page.locator(".faq-q").first.click()
        check("I12 FAQ : un 2e clic referme", page.evaluate(FAQ)[0][:2] == ["false", True])
        page.context.close()

        browser.close()
    server.shutdown()
    print("OK" if not failures else f"{len(failures)} échec(s)")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
