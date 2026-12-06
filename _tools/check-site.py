#!/usr/bin/env python3
"""Contrôle rapide du site avant un push : python3 _tools/check-site.py

- chaque bloc JSON-LD de chaque page doit être du JSON valide ;
- chaque lien interne « #ancre » de la barre mobile (.sticky-cta) doit viser un id de la page.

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

for e in errors:
    print("ERREUR", e)
print(f"{blocks} blocs JSON-LD vérifiés, {len(errors)} erreur(s).")
sys.exit(1 if errors else 0)
