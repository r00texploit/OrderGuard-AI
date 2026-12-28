"""Export the latest recorded run as a portable, read-only interactive report."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
assets = root / "static"


def read(name):
    return (assets / name).read_text(encoding="utf-8")


data = json.loads((root / "reports" / "evaluation.json").read_text(encoding="utf-8"))
payload = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
html = read("index.html").replace(
    '<link rel="stylesheet" href="ui.css">', "<style>" + read("ui.css") + "</style>"
)
html = html.replace(
    '<script src="ui.js"></script>',
    "<script>window.OFFLINE_REPORT="
    + payload
    + ";</script><script>"
    + read("ui.js")
    + "</script>",
)
out = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else root / "reports" / "OrderGuard-Review.html"
)
out.write_text(html, encoding="utf-8")
print(out)
