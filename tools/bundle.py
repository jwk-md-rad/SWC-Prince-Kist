#!/usr/bin/env python3
"""Bundle the workshop website into one self-contained HTML file.

Usage: python3 bundle.py <bron-map> <uit.html>

<bron-map> holds index.html, ct/*.js and media/*. Every image is inlined as
a data URI, every CT case script is inlined, and every video becomes a
Blob URL at load time. The result is then encrypted by publish.sh, so that
nothing of the workshop sits unencrypted in this public repository.
"""
import base64, json, mimetypes, pathlib, re, sys

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
html = (src / "index.html").read_text(encoding="utf-8")


def b64(p):
    return base64.b64encode(p.read_bytes()).decode("ascii")


# 1. Videos: base64 in a JSON block, turned into Blob URLs before the deck starts.
videos = {}

def vid(m):
    p = src / m.group(2)
    key = f"v{len(videos)}"
    videos[key] = {"type": mimetypes.guess_type(p.name)[0] or "video/mp4", "b64": b64(p)}
    return f'{m.group(1)}data-inline-video="{key}"'

html = re.sub(r'(<video\b[^>]*?)src="(media/[^"]+)"', vid, html)

# 2. Images (src= and poster=) as data URIs.
def img(m):
    p = src / m.group(2)
    mt = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f'{m.group(1)}="data:{mt};base64,{b64(p)}"'

html = re.sub(r'\b(src|poster)="(media/[^"]+\.(?:jpe?g|png|webp|gif|svg))"', img, html)

leftover = re.findall(r'"(media/[^"]+)"', html)
if leftover:
    sys.exit(f"Niet ingepakt (onbekend type): {leftover}")

# 3. CT cases: inline the scripts, and let the dynamic loader load an empty script.
loader = "sc.src=`ct/${id}.js`"
if loader not in html:
    sys.exit("CT-lader niet gevonden in index.html; pas bundle.py aan.")
html = html.replace(loader, "sc.src=URL.createObjectURL(new Blob([''],{type:'text/javascript'}))")
ct = "".join(
    f"<script>{p.read_text(encoding='utf-8')}</script>\n" for p in sorted((src / "ct").glob("*.js"))
)

boot = ""
if videos:
    boot = (
        '<script type="application/json" id="inline-videos">' + json.dumps(videos) + "</script>\n"
        "<script>(()=>{const V=JSON.parse(document.getElementById('inline-videos').textContent);"
        "document.querySelectorAll('video[data-inline-video]').forEach(v=>{const d=V[v.dataset.inlineVideo];"
        "const b=Uint8Array.from(atob(d.b64),c=>c.charCodeAt(0));"
        "v.src=URL.createObjectURL(new Blob([b],{type:d.type}));});})();</script>\n"
    )

# Insert before the first inline <script> of the body (the deck code).
i = html.find("<script>")
if i < 0:
    sys.exit("Geen <script> gevonden in index.html.")
html = html[:i] + ct + boot + html[i:]

out.write_text(html, encoding="utf-8")
print(f"{out}: {out.stat().st_size/1e6:.1f} MB, {len(videos)} video('s)")
