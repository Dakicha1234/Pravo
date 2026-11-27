"""Turn a конспект .docx (full or short guide, topics 1-59) into app data JSON.

Usage:
  pandoc guide.docx -t html5 --wrap=none -o guide.html
  python3 parse_konspekt.py guide.html full|short out.json

Each topic becomes an ordered list of blocks:
  k = sum (Накратко) | core | trap (Внимавай) | plan (план на отговора) | ex (пример) | note (актуално)
  t = block title, h = cleaned HTML of the block body
Plus `pts`: the checklist used in the oral-exam mode, and `nums`: sentences that
contain numbers, used for the numbers drill.
"""
import json
import re
import sys

from bs4 import BeautifulSoup, NavigableString, Tag

src, mode, out = sys.argv[1], sys.argv[2], sys.argv[3]
assert mode in ("full", "short")
soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
root = soup.body or soup

# --- clean markup -------------------------------------------------------
for bq in root.find_all("blockquote"):
    bq.unwrap()
for cg in root.find_all("colgroup"):
    cg.decompose()
for tag in root.find_all(True):
    keep = {k: v for k, v in tag.attrs.items() if k in ("colspan", "rowspan", "href")}
    tag.attrs = keep
for a in root.find_all("a"):
    if not str(a.get("href", "")).startswith("https://"):
        a.unwrap()
# pandoc puts every row of these tables in <thead> as <th>: keep row 1 as header, rest as body cells
for table in root.find_all("table"):
    rows = table.find_all("tr")
    if not rows:
        continue
    new_table = soup.new_tag("table")
    thead, tbody = soup.new_tag("thead"), soup.new_tag("tbody")
    new_table.append(thead)
    new_table.append(tbody)
    for i, tr in enumerate(rows):
        tr = tr.extract()
        if i > 0:
            for cell in tr.find_all(["th", "td"], recursive=False):
                cell.name = "td"
        (thead if i == 0 else tbody).append(tr)
    table.replace_with(new_table)


def text_of(el):
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).replace(" ,", ",").replace(" .", ".").strip()


def label_of(p):
    """Return (label, rest_html) when a paragraph starts with a bold label."""
    if not isinstance(p, Tag) or p.name != "p":
        return None
    first = next((c for c in p.children if not (isinstance(c, NavigableString) and not c.strip())), None)
    if not isinstance(first, Tag) or first.name != "strong":
        return None
    label = text_of(first)
    rest = p.decode_contents().split(str(first), 1)[1] if str(first) in p.decode_contents() else ""
    rest = re.sub(r"^\s*(?:[:.–-]|--)\s*", "", rest).strip()
    return label.rstrip(":. ").strip(), rest


def kind_of(label):
    l = label.lower()
    if l.startswith("накратко"):
        return "sum"
    if l.startswith("внимавай"):
        return "trap"
    if l.startswith("план") or "подредиш на изпита" in l:
        return "plan"
    if l.startswith("пример") or l.startswith("реален пример"):
        return "ex"
    if l.startswith("актуално") or l.startswith("допълнително"):
        return "note"
    return "core"


def html_of(el):
    if el.name == "table":
        return '<div class="tw">' + str(el) + "</div>"
    return str(el)


sections, topics = [], []
section = None
topic = None
for el in [c for c in root.children if isinstance(c, Tag)]:
    if el.name == "h1":
        continue
    if el.name == "h2":
        section = text_of(el).replace("--", "–")
        sections.append(section)
        continue
    if el.name == "h3":
        m = re.match(r"Тема (\d+)\.\s*(.+)$", text_of(el))
        if not m:
            topic = None  # e.g. "Източници и бележка"
            continue
        topic = {"id": m.group(1), "num": int(m.group(1)), "title": m.group(2).replace("--", "–"),
                 "group": section, "blocks": []}
        topics.append(topic)
        continue
    if topic is None:
        continue
    blocks = topic["blocks"]
    cur = blocks[-1] if blocks else None
    if el.name == "h4":
        t = text_of(el).replace("--", "–")
        k = kind_of(t)
        if k == "core":
            t = re.sub(r"^\d+\.\s*", "", t)
        blocks.append({"k": k, "t": t, "els": []})
        continue
    lab = label_of(el)
    if lab:
        label, rest = lab
        k = kind_of(label)
        split = mode == "short" or k in ("sum", "trap") or (k == "plan") or cur is None or cur["k"] in ("sum", "trap")
        if split:
            blocks.append({"k": k, "t": label.replace("--", "–"), "els": [], "lead": rest})
            continue
    if cur is None or cur["k"] == "sum":
        blocks.append({"k": "core", "t": "Основни данни", "els": [el]})
        continue
    cur["els"].append(el)

# --- serialise ------------------------------------------------------------
out_topics = []
for t in topics:
    blocks = []
    for b in t["blocks"]:
        h = ""
        if b.get("lead"):
            h += "<p>" + b["lead"] + "</p>"
        h += "".join(html_of(e) for e in b["els"])
        h = re.sub(r">\s+<", "><", h.replace("--", "–"))
        blocks.append({"k": b["k"], "t": b["t"], "h": h, "_els": b["els"], "_lead": b.get("lead", "")})

    # checklist points for the exam mode
    pts = []
    for i, b in enumerate(blocks):
        if b["k"] not in ("core", "trap"):
            continue
        pts.append({"b": i, "trap": b["k"] == "trap"})

    # numbers drill: sentences with digits
    nums = []
    seen = set()
    for i, b in enumerate(blocks):
        if b["k"] in ("plan",):
            continue
        pieces = []
        if b["_lead"]:
            pieces.append(BeautifulSoup(b["_lead"], "html.parser").get_text(" ", strip=True))
        for e in b["_els"]:
            if e.name in ("ul", "ol"):
                pieces += [text_of(li) for li in e.find_all("li", recursive=False)]
            elif e.name == "table":
                heads = [text_of(th) for th in e.find_all("th")]
                for tr in e.tbody.find_all("tr") if e.tbody else []:
                    cells = [text_of(td) for td in tr.find_all("td")]
                    if len(cells) >= 2:
                        if heads and len(heads) == len(cells) and len(cells) > 2:
                            pieces.append(cells[0] + ": " + "; ".join(f"{h} – {c}" for h, c in zip(heads[1:], cells[1:])))
                        else:
                            pieces.append(cells[0] + ": " + "; ".join(cells[1:]))
            else:
                pieces.append(text_of(e))
        for piece in pieces:
            piece = re.sub(r"\s+", " ", piece.replace("--", "–")).strip()
            sents = []
            for s in re.split(r"(?<=[.!?])\s+(?=[А-ЯA-Z„(])", piece):
                sents += re.split(r"(?<=;)\s+", s) if len(s) > 320 else [s]
            for s in sents:
                s = s.strip()
                if 25 <= len(s) <= 320 and re.search(r"\d", s) and s not in seen:
                    seen.add(s)
                    nums.append({"b": i, "a": s})

    for b in blocks:
        del b["_els"], b["_lead"]
    out_topics.append({"id": t["id"], "num": t["num"], "title": t["title"], "group": t["group"],
                       "blocks": blocks, "pts": pts, "nums": nums})

json.dump({"topics": out_topics}, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(mode, len(out_topics), "topics")
for t in out_topics:
    kinds = {}
    for b in t["blocks"]:
        kinds[b["k"]] = kinds.get(b["k"], 0) + 1
    print(t["id"], len(t["pts"]), "pts", len(t["nums"]), "nums", kinds, "|", " / ".join(b["t"][:28] for b in t["blocks"])[:160])
