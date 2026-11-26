"""Wrap src/app.html (page body, as published to claude.ai) into a standalone index.html."""
from pathlib import Path

root = Path(__file__).resolve().parent.parent
body = (root / "src" / "app.html").read_text(encoding="utf-8")
head = (
    '<!doctype html><html lang="bg"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
    "<style>body{margin:0}[hidden]{display:none!important}img{max-width:100%}</style>"
    "</head><body>\n"
)
(root / "index.html").write_text(head + body + "\n</body></html>\n", encoding="utf-8")
print("index.html written")
