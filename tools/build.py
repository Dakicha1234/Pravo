"""Build the standalone pages from src/app.html (the page body, as published to claude.ai).

index.html                 loads data/*.json on demand (for the web link)
izpitna-zala-offline.html  has all three materials inlined (one file that works anywhere)
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
body = (root / "src" / "app.html").read_text(encoding="utf-8")
head = (
    '<!doctype html><html lang="bg"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
    "<style>body{margin:0}[hidden]{display:none!important}img{max-width:100%}</style>"
    "</head><body>\n"
)
tail = "\n</body></html>\n"
(root / "index.html").write_text(head + body + tail, encoding="utf-8")

data = {k: json.loads((root / "data" / f"{k}.json").read_text(encoding="utf-8")) for k in ("qa", "full", "short")}
inline = "<script>window.__DATA__ = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c") + ";</script>\n"
(root / "izpitna-zala-offline.html").write_text(head + inline + body + tail, encoding="utf-8")
print("index.html and izpitna-zala-offline.html written")
