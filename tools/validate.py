#!/usr/bin/env python3
"""Checks every page in the site folder. Exits 1 if anything fails."""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VOID = set("area base br col embed hr img input link meta source track wbr".split())
UK = re.compile(r"\b(\w+(?:isation|ised|ising)|colou?rful?ly|colour\w*|behaviour\w*|centre\w*|programme\w*)\b", re.I)
UK_OK = {"raised", "advised", "exercised", "promised", "raising", "advising", "surprising", "surprised", "rising", "exercising"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.errs, self.ids, self.links, self.heads = [], [], [], [], []
        self.title, self.desc, self.noindex, self.text = "", False, False, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.stack.append((tag, self.getpos()[0]))
        if a.get("id"):
            self.ids.append(a["id"])
        if re.fullmatch(r"h[1-6]", tag):
            self.heads.append((int(tag[1]), self.getpos()[0]))
        if tag == "img" and "alt" not in a:
            self.errs.append(f"line {self.getpos()[0]}: img without alt")
        if a.get("target") == "_blank" and "noopener" not in (a.get("rel") or ""):
            self.errs.append(f"line {self.getpos()[0]}: target=_blank without noopener")
        if tag == "meta" and a.get("name") == "description" and a.get("content"):
            self.desc = True
        if tag == "meta" and a.get("name") == "robots" and "noindex" in a.get("content", ""):
            self.noindex = True
        for k in ("href", "src", "data-src"):
            if a.get(k) and tag != "use":
                self.links.append((a[k], self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1][0] != tag:
            self.errs.append(f"line {self.getpos()[0]}: unexpected </{tag}>, open: {self.stack[-1:]}")
            return
        self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "title":
            self.title += data
        if not self.stack or self.stack[-1][0] not in ("script", "style"):
            self.text.append(data)


pages = {}
for f in sorted(ROOT.glob("*.html")):
    p = Page()
    p.raw = f.read_text(encoding="utf-8")
    p.feed(p.raw)
    p.close()
    pages[f.name] = p

failed = 0
for name, p in pages.items():
    e = p.errs
    e += [f"line {n}: <{t}> never closed" for t, n in p.stack]
    if sum(1 for h, _ in p.heads if h == 1) != 1:
        e.append("needs exactly one h1")
    for (a, _), (b, n) in zip(p.heads, p.heads[1:]):
        if b > a + 1:
            e.append(f"line {n}: heading jumps h{a} to h{b}")
    e += [f"duplicate id {i}" for i in sorted({i for i in p.ids if p.ids.count(i) > 1})]
    if not p.title.strip():
        e.append("missing title")
    if not p.desc:
        e.append("missing meta description")
    if not p.noindex:
        e.append("missing noindex (preview pages need it)")
    if re.search("[–—]|&[mn]dash;", p.raw):
        e.append("em or en dash found")
    e += [f"UK spelling: {w}" for w in UK.findall(" ".join(p.text)) if w.lower() not in UK_OK]
    for href, n in p.links:
        if re.match(r"(https?:|mailto:|tel:|data:)", href):
            continue
        path, _, frag = href.partition("#")
        if path and not (ROOT / path).exists():
            e.append(f"line {n}: missing file {path}")
        target = pages.get(path or name)
        if frag and target and frag not in target.ids:
            e.append(f"line {n}: dead anchor {href}")
    print(("FAIL " if e else "ok   ") + name)
    for x in e:
        print("     " + x)
    failed += bool(e)
if not pages:
    print("no pages found")
sys.exit(1 if failed or not pages else 0)
