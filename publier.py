"""Contrôle l'édition du jour (index.html), l'archive et supprime celles de plus de 7 jours.
Usage : python3 publier.py AAAA-MM-JJ"""
import datetime as d, html, json, pathlib, re, sys
from html.parser import HTMLParser

racine = pathlib.Path(__file__).parent
jour = d.date.fromisoformat(sys.argv[1])
page = racine / "index.html"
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

arch = racine / "archives"; arch.mkdir(exist_ok=True)
(arch / f"{jour}.html").write_text(h, encoding="utf-8")
garde = []
for f in sorted(arch.glob("????-??-??.html"), reverse=True):
    if (jour - d.date.fromisoformat(f.stem)).days > 7: f.unlink(); print("supprimée", f.stem)
    else: garde.append(f.stem)
(arch / "editions.json").write_text(json.dumps(garde), encoding="utf-8")
print("total", total, "mots,", minutes, "min ; éditions :", garde)
