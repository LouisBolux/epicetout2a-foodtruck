#!/usr/bin/env python3
"""Contrôle rapide du site avant un push : python3 _tools/check-site.py

- chaque bloc JSON-LD de chaque page doit être du JSON valide ;
- chaque lien interne « #ancre » de la barre mobile (.sticky-cta) doit viser un id de la page ;
- chaque lien /x.html, URL epicetout2a.fr/x.html et <loc> du sitemap doit viser un fichier existant,
  et aucun ne doit viser la page de renvoi location-airstream-corse.html ;
- « Airstream » ne doit apparaître dans aucune page ni dans llms.txt (consigne du propriétaire).

Sans dépendance. Le dossier commence par « _ » : GitHub Pages ne le publie pas.
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors = []
blocks = 0

for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))):
    name = os.path.basename(path)
    html = open(path, encoding="utf-8").read()

    for i, block in enumerate(re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S), 1):
        blocks += 1
        try:
            json.loads(block)
        except json.JSONDecodeError as e:
            errors.append(f"{name} : JSON-LD n°{i} invalide ({e})")

    bar = re.search(r'<div class="sticky-cta"[^>]*>(.*?)</div>', html, re.S)
    if bar:
        ids = set(re.findall(r'\bid="([^"]+)"', html))
        for anchor in re.findall(r'href="#([^"]+)"', bar.group(1)):
            if anchor not in ids:
                errors.append(f"{name} : la barre mobile pointe vers #{anchor}, absent de la page")

REDIRECT = "location-airstream-corse.html"  # page de renvoi, seule trace voulue du nom


def check_links(name, text):
    for target in re.findall(r'(?:href="/|epicetout2a\.fr/|<loc>https://epicetout2a\.fr/)([\w.-]+\.html)', text):
        if not os.path.exists(os.path.join(ROOT, target)):
            errors.append(f"{name} : lien vers {target}, fichier absent")
        elif target == REDIRECT and name != REDIRECT:
            errors.append(f"{name} : lien vers la page de renvoi {target}")


for path in sorted(glob.glob(os.path.join(ROOT, "*.html"))) + [os.path.join(ROOT, f) for f in ("sitemap.xml", "llms.txt")]:
    name = os.path.basename(path)
    text = open(path, encoding="utf-8").read()
    check_links(name, text)
    if re.search("airstream", text.replace(REDIRECT, ""), re.I):
        errors.append(f"{name} : mention « Airstream »")

for e in errors:
    print("ERREUR", e)
print(f"{blocks} blocs JSON-LD vérifiés, {len(errors)} erreur(s).")
sys.exit(1 if errors else 0)
