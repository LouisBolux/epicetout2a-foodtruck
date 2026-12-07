#!/usr/bin/env python3
"""Contrôle rapide du site avant un push : python3 _tools/check-site.py

- chaque bloc JSON-LD de chaque page doit être du JSON valide ;
- chaque lien interne « #ancre » de la barre mobile (.sticky-cta) doit viser un id de la page ;
- chaque lien /x.html, URL epicetout2a.fr/x.html et <loc> du sitemap doit viser un fichier existant,
  et aucun ne doit viser la page de renvoi location-airstream-corse.html ;
- « Airstream » ne doit apparaître dans aucune page ni dans llms.txt (consigne du propriétaire).
- chaque ancre « #x » doit viser un id de la page, et « /#x » un id de index.html ;
- chaque page doit charger le script Umami et garder ses événements (liste UMAMI ci-dessous : à mettre à jour si on en retire un exprès) ;
- tout formulaire Google intégré doit utiliser FORM_ID, et chaque page à devis doit l'avoir ;
- aucune taille de texte sous 15 px dans style.css ni dans les attributs style des pages.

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

FORM_ID = "1FAIpQLSf5eveps2gGEFy8Tv-64gZN31ZPmy3rHvhoXDEOoudxI9ECpg"
STICKY = "click_sticky_appeler click_sticky_devis click_sticky_facebook"
DEVIS = "click_contact_appeler click_contact_whatsapp click_form_fullscreen " + STICKY + " click_sticky_instagram"
SOCIAL = "click_facebook_footer click_facebook_status click_instagram_status"
UMAMI = {
    "index.html": SOCIAL + " click_contact_appeler click_contact_whatsapp click_contact_whatsapp_en click_facebook"
                  " click_facebook_plats click_form_fullscreen click_google_maps click_google_review"
                  " click_google_review_footer click_instagram click_instagram_en click_instagram_plats"
                  " click_itineraire_quotidien click_sticky_itineraire click_tripadvisor_footer"
                  " click_tripadvisor_review " + STICKY,
    "mariage-corse-du-sud.html": SOCIAL + " " + DEVIS,
    "seminaire-evenement-entreprise-corse.html": SOCIAL + " " + DEVIS,
    "anniversaire-fete-privee-corse.html": SOCIAL + " " + DEVIS,
    "location-foodtruck-corse.html": SOCIAL + " " + DEVIS,
    "prix-foodtruck-privatisation-corse.html": SOCIAL + " " + DEVIS + " click_facebook",
    "zones-intervention-corse-du-sud.html": SOCIAL + " " + DEVIS + " click_facebook",
    "confidentialite.html": SOCIAL,
    "mentions-legales.html": SOCIAL,
    "404.html": SOCIAL,
}
read = lambda f: open(os.path.join(ROOT, f), encoding="utf-8").read()
index_ids = set(re.findall(r'\bid="([^"]+)"', read("index.html")))

for name, expected in UMAMI.items():
    html = read(name)
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    for anchor in re.findall(r'href="#([^"]+)"', html):
        if anchor not in ids:
            errors.append(f"{name} : lien #{anchor}, id absent de la page")
    for anchor in re.findall(r'href="/#([^"]+)"', html):
        if anchor not in index_ids:
            errors.append(f"{name} : lien /#{anchor}, id absent de index.html")
    if 'data-website-id="0911120c-8500-4a94-bd0d-f16f8f810167"' not in html:
        errors.append(f"{name} : script Umami absent")
    events = set(re.findall(r'data-umami-event="([^"]+)"', html))
    for ev in sorted(set(expected.split()) - events):
        errors.append(f"{name} : événement Umami {ev} disparu")
    forms = set(re.findall(r'docs\.google\.com/forms/d/e/([\w-]+)', html))
    if forms - {FORM_ID}:
        errors.append(f"{name} : formulaire Google inattendu {forms - {FORM_ID}}")
    if "click_form_fullscreen" in expected and FORM_ID not in forms:
        errors.append(f"{name} : formulaire de devis absent")
    for size in re.findall(r'style="[^"]*font-size:\s*([\d.]+(?:px|rem))', html):
        if float(size[:-3] if size.endswith("rem") else size[:-2]) * (16 if size.endswith("rem") else 1) < 15:
            errors.append(f"{name} : texte en {size} (15 px min)")

for n, line in enumerate(read("assets/css/style.css").splitlines(), 1):
    for size in re.findall(r'font-size:\s*([\d.]+(?:px|rem))', line):
        if float(size[:-3] if size.endswith("rem") else size[:-2]) * (16 if size.endswith("rem") else 1) < 15:
            errors.append(f"style.css:{n} : texte en {size} (15 px min)")

missing = {os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "*.html"))} - set(UMAMI) - {"location-airstream-corse.html"}
missing = {m for m in missing if not m.startswith("google")}
if missing:
    errors.append(f"pages non couvertes par UMAMI : {sorted(missing)}")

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
