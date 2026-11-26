"""Wrap src/app.html (page body, as published to claude.ai) into a standalone index.html
with the questions inlined, so it works from any host or as a local file."""
from pathlib import Path

root = Path(__file__).resolve().parent.parent
body = (root / "src" / "app.html").read_text(encoding="utf-8")
head = (
    '<!doctype html><html lang="bg"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
    "<style>body{margin:0}[hidden]{display:none!important}img{max-width:100%}</style>"
    "</head><body>\n"
)
data = (root / "questions.json").read_text(encoding="utf-8").replace("<", "\\u003c")
head += "<script>window.__QUESTIONS__ = " + data + ";</script>\n"
(root / "index.html").write_text(head + body + "\n</body></html>\n", encoding="utf-8")
print("index.html written")
