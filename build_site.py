"""Build a static video page, a portable report and a browser-only Python sandbox."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

from orderguard.evidence import dashboard

root = Path(__file__).resolve().parent
site = root / "site"
out = Path(sys.argv[1]).resolve()
video = Path(sys.argv[2]).resolve()
out.mkdir(parents=True, exist_ok=True)
if out == root or root in out.parents:
    raise ValueError("Use an output folder outside the repository")


def read(p):
    return p.read_text(encoding="utf-8")


def js(value):
    return json.dumps(value, ensure_ascii=False).replace("<", r"\u003c")


def write(file, value):
    (out / file).write_text(value, encoding="utf-8")


subprocess.run(
    [sys.executable, str(root / "build_report.py"), str(out / "report.html")],
    check=True,
)
files = ["data/intent_examples.json"] + [
    "orderguard/" + part + ".py"
    for part in ("__init__", "store", "language", "intent", "ollama", "trace", "agent")
]
bundle = {file: read(root / file) for file in files}
config = (
    "window.projectFiles="
    + js(bundle)
    + ";window.clientCode="
    + js(read(site / "desk.py"))
    + ";window.savedEvaluation="
    + js(dashboard())
    + ";"
)
page = read(root / "static/index.html").replace(
    '<link rel="stylesheet" href="ui.css">',
    "<style>" + read(root / "static/ui.css") + "</style>",
)
page = page.replace(
    '<div id="view">',
    """<section class="card pad method"><strong id="boot-note">Loading Python in this tab…</strong><p>First load downloads the browser runtime. You can also
<a href="report.html" target="_blank" rel="noopener">inspect the recorded run</a> or <a href="index.html" target="_blank" rel="noopener">watch the demo</a>.</p></section>
<p class="blurb" dir="ltr">Browser edition · Local Python rules and SQLite · Refresh resets this sandbox · Test messages only · <a href="index.html">Video and setup</a></p><div id="view">""",
)
page = page.replace(
    '<script src="ui.js"></script>',
    '<script src="https://cdn.jsdelivr.net/pyodide/v0.29.3/full/pyodide.js"></script><script>'
    + config
    + "</script><script>"
    + read(site / "boot.js")
    + "</script><script>"
    + read(root / "static/ui.js")
    + "</script>",
)
write("desk.html", page)
write("index.html", read(site / "index.html"))
write(".nojekyll", "")
shutil.copyfile(video, out / "OrderGuard-Demo.mp4")
