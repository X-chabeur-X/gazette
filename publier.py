"""Contrôle l'édition du jour (edition.html), l'archive, garde les 7 dernières éditions
et refait le kiosque (index.html).
Usage : python3 publier.py AAAA-MM-JJ"""
import datetime as d, html, json, pathlib, re, sys
from html.parser import HTMLParser

racine = pathlib.Path(__file__).parent
jour = d.date.fromisoformat(sys.argv[1])
page = racine / "edition.html"
h = page.read_text(encoding="utf-8")
h, n = re.subn(r'<meta name="edition" content="[^"]*">', f'<meta name="edition" content="{jour}">', h)
assert n == 1, "balise edition absente"

VIDES = {"meta", "link", "br", "img", "hr", "input"}
class Verif(HTMLParser):
    pile = []
    def handle_starttag(self, t, a):
        if t not in VIDES: self.pile.append(t)
    def handle_startendtag(self, t, a): pass
    def handle_endtag(self, t):
        assert self.pile and self.pile[-1] == t, f"balise mal fermée : {t} ligne {self.getpos()[0]}"
        self.pile.pop()
v = Verif(); v.feed(h); assert not v.pile, v.pile

total = 0
for s in ("monde", "france", "economie", "sport", "medecine", "culture"):
    m = re.search(rf'<section id="{s}">.*?</section>', h, re.S)
    assert m, f"section absente : {s}"
    t = re.sub(r'<p class="src">.*?</p>|<svg.*?</svg>', " ", m[0], flags=re.S)
    mots = len(html.unescape(re.sub("<[^>]+>", " ", t)).split()); total += mots
    demi = max(2, round(mots / 100))
    duree = f"{demi // 2} min" + (" 30" if demi % 2 else "")
    h, n = re.subn(rf'(href="#{s}">[^<]+<span>)[^<]*', lambda k: k[1] + duree, h)
    assert n == 1, s
    print(s, mots, duree)
minutes = round(total / 200)
assert minutes <= 10, f"trop long : {total} mots"
h, n = re.subn(r"Lecture\s*:\s*\d+ minutes", f"Lecture\u00a0: {minutes} minutes", h); assert n == 1
page.write_text(h, encoding="utf-8")

une = re.search(r'<template id="une">\s*<h3>(.*?)</h3>\s*(<svg.*?</svg>)\s*</template>', h, re.S)
assert une, "bloc <template id=une> absent : il faut un <h3> puis un <svg>"
assert 'viewBox="0 0 200 130"' in une[2], "le schéma de une doit avoir viewBox 0 0 200 130"

arch = racine / "archives"; arch.mkdir(exist_ok=True)
(arch / f"{jour}.html").write_text(h, encoding="utf-8")
garde = []
for f in sorted(arch.glob("????-??-??.html"), reverse=True):
    if (jour - d.date.fromisoformat(f.stem)).days >= 7: f.unlink(); print("supprimée", f.stem)
    else: garde.append(f.stem)
(arch / "editions.json").write_text(json.dumps(garde), encoding="utf-8")

JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
cartes = []
for j in garde:
    t = (arch / f"{j}.html").read_text(encoding="utf-8")
    u = re.search(r'<template id="une">\s*<h3>(.*?)</h3>\s*(<svg.*?</svg>)\s*</template>', t, re.S)
    if not u: print("sans une :", j); continue
    j2 = d.date.fromisoformat(j)
    date = f"{JOURS[j2.weekday()].capitalize()} {j2.day} {MOIS[j2.month - 1]}"
    autres = []
    for s in ("france", "medecine"):
        m = re.search(rf'<section id="{s}">.*?<h3>(.*?)</h3>', t, re.S)
        autres.append(f"<li>{m[1]}</li>")
    cartes.append(f'''<a class="une" href="/gazette/archives/{j}.html" data-jour="{j}"><b>La Petite Gazette</b><small>{date}</small><h2>{u[1]}</h2>{u[2]}<ul>{"".join(autres)}</ul><i>À lire</i></a>''')
k = racine / "index.html"
t = k.read_text(encoding="utf-8")
t, n = re.subn(r"<!--UNES-->.*?<!--/UNES-->", lambda _: "<!--UNES-->" + "\n".join(cartes) + "<!--/UNES-->", t, flags=re.S); assert n == 1
t, n = re.subn(r'<meta name="edition" content="[^"]*">', f'<meta name="edition" content="{garde[0]}">', t); assert n == 1
k.write_text(t, encoding="utf-8")
print("total", total, "mots,", minutes, "min ; kiosque :", garde)
