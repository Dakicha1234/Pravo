"""Turn the plain-text export of the exam Q&A document into questions.json.

Usage: python3 parse_docx_text.py input.txt output.json
(input made with: pandoc questions.docx -t plain --wrap=none -o input.txt)
"""
import json, re, sys

src, out = sys.argv[1], sys.argv[2]
paras = [p.strip() for p in open(src, encoding="utf-8").read().split("\n\n")]
paras = [re.sub(r"\s+", " ", p) for p in paras if p.strip()]

groups, topics = [], []
group = None
topic = None
extra = 0
q_re = re.compile(r"^(\d+)\.\s+(.*)$")
for i, p in enumerate(paras):
    nxt = paras[i + 1] if i + 1 < len(paras) else ""
    nxt2 = paras[i + 2] if i + 2 < len(paras) else ""
    is_group = p.startswith("Теми ") and ":" in p
    if not is_group and ":" in p and len(p) < 80 and not q_re.match(p) and not p.startswith("→"):
        is_group = nxt.startswith("Тема ") or (not nxt.startswith("→") and bool(q_re.match(nxt2)))
    if is_group:
        group = p
        groups.append(p)
        continue
    m = re.match(r"^Тема (\d+) – (.+)$", p)
    if m:
        topic = {"id": m.group(1), "num": int(m.group(1)), "title": m.group(2), "group": group, "qs": []}
        topics.append(topic)
        continue
    if p.startswith("→"):
        if topic and topic["qs"]:
            topic["qs"][-1]["a"] = p.lstrip("→ ").strip()
        continue
    m = q_re.match(p)
    if m and topic is not None:
        text = m.group(2)
        trap = text.startswith("Капан:")
        if trap:
            text = text[len("Капан:"):].strip()
        topic["qs"].append({"q": text, "a": "", "trap": trap})
        continue
    if group and q_re.match(nxt):
        # Unnumbered extra section inside a group (e.g. "Частни жалби")
        extra += 1
        topic = {"id": f"x{extra}", "num": None, "title": p, "group": group, "qs": []}
        topics.append(topic)

for t in topics:
    for q in t["qs"]:
        assert q["a"], (t["title"], q["q"])
json.dump({"topics": topics}, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
n = sum(len(t["qs"]) for t in topics)
print(groups)
print(len(topics), "topics,", n, "questions,", sum(q["trap"] for t in topics for q in t["qs"]), "traps")
for t in topics:
    print(t["id"], len(t["qs"]), t["title"])
