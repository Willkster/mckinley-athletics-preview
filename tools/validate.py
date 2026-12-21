#!/usr/bin/env python3
"""Checks every page of the built site. Exits 1 if anything fails.

Usage: python3 tools/validate.py SITE_DIR [--base /mckinley-athletics-preview] [--strict] [--launched]

SITE_DIR is Jekyll's output (_site). --base is the baseurl to strip from links.
Without --strict, dashes and UK spellings are warnings, so an editor's typo
doesn't block the site. With --strict they fail too. Run strict before merging.
--launched flips the noindex check: every page must be indexable.
"""
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

args = sys.argv[1:]
strict = "--strict" in args
launched = "--launched" in args
base = ""
if "--base" in args:
    base = args[args.index("--base") + 1].rstrip("/")
pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--base")]
ROOT = Path(pos[0] if pos else "_site").resolve()

VOID = set("area base br col embed hr img input link meta source track wbr".split())
UK = re.compile(r"\b(\w+(?:isation|ised|ising)|colou?rful?ly|colour\w*|behaviour\w*|centre\w*|programme\w*|honour\w*|favourite\w*|organis\w*)\b", re.I)
UK_OK = {"raised", "advised", "exercised", "promised", "raising", "advising", "surprising", "surprised", "rising",
         "exercising", "devised", "revised", "supervised", "supervising", "televised", "comprised", "franchised"}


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
        if tag == "meta" and a.get("name") == "description" and (a.get("content") or "").strip():
            self.desc = True
        if tag == "meta" and a.get("name") == "robots" and "noindex" in (a.get("content") or ""):
            self.noindex = True
        for k in ("href", "src"):
            if a.get(k) and tag != "use":
                self.links.append((a[k], self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.stack.pop()

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1][0] != tag:
            self.errs.append(f"line {self.getpos()[0]}: unexpected </{tag}>, open: {self.stack[-1:]}")
            return
        self.stack.pop()

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "title":
            self.title += data
        if not self.stack or self.stack[-1][0] not in ("script", "style"):
            self.text.append(data)


def resolve(href, page_path):
    """Turns a link into a file path inside ROOT, or None if it isn't internal."""
    if re.match(r"(https?:|mailto:|tel:|data:|//)", href):
        return None
    path = unquote(href.split("#")[0].split("?")[0])
    if not path:
        return page_path
    if path.startswith("/"):
        if base and (path == base or path.startswith(base + "/")):
            path = path[len(base):] or "/"
        elif base:
            return "BASE"  # an absolute link that skips the baseurl breaks on the preview
        target = ROOT / path.lstrip("/")
    else:
        target = page_path.parent / path
    if path.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target.resolve()


pages = {}
for f in sorted(ROOT.rglob("*.html")):
    p = Page()
    p.raw = f.read_text(encoding="utf-8")
    p.feed(p.raw)
    p.close()
    pages[f.resolve()] = p

failed = 0
for path, p in pages.items():
    name = str(path.relative_to(ROOT))
    e, w = p.errs, []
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
    if launched and p.noindex:
        e.append("noindex still on a launched page")
    if not launched and not p.noindex:
        e.append("missing noindex (preview pages need it)")
    style = e if strict else w
    if re.search("[\u2013\u2014]|&[mn]dash;", p.raw):
        style.append("em or en dash found")
    style += [f"UK spelling: {x}" for x in UK.findall(" ".join(p.text)) if x.lower() not in UK_OK]
    for href, n in p.links:
        t = resolve(href, path)
        if t is None:
            continue
        if t == "BASE":
            e.append(f"line {n}: link skips the baseurl: {href}")
            continue
        if not t.exists():
            e.append(f"line {n}: missing file {href}")
            continue
        frag = href.partition("#")[2]
        target = pages.get(t)
        if frag and target and frag not in target.ids:
            e.append(f"line {n}: dead anchor {href}")
    print(("FAIL " if e else "ok   ") + name)
    for x in e:
        print("     " + x)
    for x in w:
        print("     warning: " + x)
    failed += bool(e)
if not pages:
    print(f"no pages found in {ROOT}")
sys.exit(1 if failed or not pages else 0)
