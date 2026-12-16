#!/usr/bin/env python3
"""Bundle the workshop website into one self-contained HTML file.

Usage: python3 bundle.py <bron-map> <uit.html> [--split <site-map>]

With --split, CT scripts and videos are not inlined but written as
AES-GCM-encrypted files to <site-map>/assets/ (key derived from SWC_PW and
the salt in .staticrypt.json), and fetched + decrypted by the page. This keeps
index.html well under GitHub's 100 MB limit. Needs http(s), not file://.

<bron-map> holds index.html, ct/*.js and media/*. Every image is inlined as
a data URI, every CT case script is inlined, and every video becomes a
Blob URL at load time. The result is then encrypted by publish.sh, so that
nothing of the workshop sits unencrypted in this public repository.
"""
import base64, json, mimetypes, pathlib, re, sys

src = pathlib.Path(sys.argv[1])
out = pathlib.Path(sys.argv[2])
split = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[3] == "--split" else None

if split:
    import hashlib, hmac, os
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    salt = json.loads((pathlib.Path(__file__).resolve().parent.parent / ".staticrypt.json").read_text())["salt"]
    KEY = hashlib.pbkdf2_hmac("sha256", os.environ["SWC_PW"].encode(), (salt + ":assets").encode(), 200_000)

    def put(rel, data):
        # Deterministic IV: unchanged files give identical ciphertext, so git doesn't grow.
        iv = hmac.new(KEY, data, hashlib.sha256).digest()[:12]
        dst = split / "assets" / (rel + ".bin")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(iv + AESGCM(KEY).encrypt(iv, data, None))
        return dst
html = (src / "index.html").read_text(encoding="utf-8")


def b64(p):
    return base64.b64encode(p.read_bytes()).decode("ascii")


# 0. Google Fonts inline (latin + latin-ext), so the site looks the same offline.
def inline_fonts(html):
    import urllib.request
    m = re.search(r'<link[^>]+href="(https://fonts\.googleapis\.com/css2\?[^"]+)"[^>]*>', html)
    if not m:
        return html
    ua = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
    try:
        url = m.group(1).replace("&amp;", "&")
        css = urllib.request.urlopen(urllib.request.Request(url, headers=ua), timeout=30).read().decode()
        blocks = re.findall(r"/\* ([\w-]+) \*/\s*(@font-face\s*\{[^}]*\})", css)
        keep = []
        for subset, block in blocks:
            if subset not in ("latin", "latin-ext"):
                continue
            furl = re.search(r"url\((https://[^)]+)\)", block).group(1)
            data = base64.b64encode(urllib.request.urlopen(furl, timeout=30).read()).decode()
            keep.append(block.replace(furl, "data:font/woff2;base64," + data))
    except Exception as e:  # offline: keep the link, browser falls back
        print("Lettertypen niet ingepakt:", e)
        return html
    html = re.sub(r'<link[^>]+href="https://fonts\.(googleapis|gstatic)\.com[^"]*"[^>]*>\s*', "", html)
    return html.replace("</head>", "<style>" + "\n".join(keep) + "</style>\n</head>", 1)

html = inline_fonts(html)

# 1. Videos: base64 in a JSON block, turned into Blob URLs before the deck starts.
videos = {}

def vid(m):
    p = src / m.group(2)
    if split:
        put(m.group(2), p.read_bytes())
        return f'{m.group(1)}data-asset-video="{m.group(2)}"'
    key = f"v{len(videos)}"
    videos[key] = {"type": mimetypes.guess_type(p.name)[0] or "video/mp4", "b64": b64(p)}
    return f'{m.group(1)}data-inline-video="{key}"'

html = re.sub(r'(<video\b[^>]*?)src="(media/[^"]+)"', vid, html)

# 2a. Image paths built in template strings (media/${expr}.jpg): look them up in a
#     map of all images in media/, filled in as data URIs.
dyn = re.compile(r'"media/\$\{([^}]+)\}\.(jpe?g|png|webp|gif|svg)"')
media_map = ""
if dyn.search(html):
    html = dyn.sub(lambda m: '"${__media(\'media/\'+(' + m.group(1) + ')+\'.' + m.group(2) + '\')}"', html)
    imgs = {f"media/{p.name}": f"data:{mimetypes.guess_type(p.name)[0]};base64,{b64(p)}"
            for p in sorted((src / "media").iterdir()) if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")}
    media_map = ('<script type="application/json" id="inline-media">' + json.dumps(imgs) + "</script>\n"
                 "<script>(()=>{let M;window.__media=k=>(M=M||JSON.parse(document.getElementById('inline-media').textContent))[k]||''})();</script>\n")

# 2. Images (src= and poster=) as data URIs.
def img(m):
    p = src / m.group(2)
    mt = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    return f'{m.group(1)}="data:{mt};base64,{b64(p)}"'

html = re.sub(r'\b(src|poster)="(media/[^"]+\.(?:jpe?g|png|webp|gif|svg))"', img, html)

leftover = re.findall(r'(?<!data-asset-video=)"(media/[^"]+)"', html)
if leftover:
    sys.exit(f"Niet ingepakt (onbekend type): {leftover}")

# 3. CT cases: inline the scripts, and let the dynamic loader load an empty script.
loader = "sc.src=`ct/${id}.js`"
if loader not in html:
    sys.exit("CT-lader niet gevonden in index.html; pas bundle.py aan.")
if split:
    i = html.index(loader)
    j = html.index("document.body.appendChild(sc)", i)
    html = (html[:i] + html[i + len(loader):j]
            + "__asset('ct/'+id+'.js','text/javascript').then(u=>{sc.src=u;document.body.appendChild(sc)}).catch(e=>sc.onerror&&sc.onerror(e))"
            + html[j + len("document.body.appendChild(sc)"):])
    for p in sorted((src / "ct").glob("*.js")):
        put("ct/" + p.name, p.read_bytes())
    ct = ("<script>window.__asset=(()=>{const k=crypto.subtle.importKey('raw',new Uint8Array(["
          + ",".join(map(str, KEY)) + "]),'AES-GCM',false,['decrypt']);"
          "return async(p,t)=>{const b=new Uint8Array(await (await fetch('assets/'+p+'.bin')).arrayBuffer());"
          "const d=await crypto.subtle.decrypt({name:'AES-GCM',iv:b.slice(0,12)},await k,b.slice(12));"
          "return URL.createObjectURL(new Blob([d],{type:t}))}})();"
          "window.__videoSrc=p=>__asset(p,'video/mp4');"
          "</script>\n")
else:
    html = html.replace(loader, "sc.src=URL.createObjectURL(new Blob([''],{type:'text/javascript'}))")
    ct = "".join(
        f"<script>{p.read_text(encoding='utf-8')}</script>\n" for p in sorted((src / "ct").glob("*.js"))
    )

boot = ""
if videos:
    boot = (
        '<script type="application/json" id="inline-videos">' + json.dumps(videos) + "</script>\n"
        "<script>(()=>{const V=JSON.parse(document.getElementById('inline-videos').textContent),U={};"
        "window.__videoSrc=async k=>U[k]||(U[k]=URL.createObjectURL(new Blob([Uint8Array.from(atob(V[k].b64),c=>c.charCodeAt(0))],{type:V[k].type})));})();</script>\n"
    )
# Videos may be created later by the deck (template strings): fill their src whenever they appear.
boot += ("<script>(()=>{const f=r=>r.querySelectorAll&&r.querySelectorAll('video[data-inline-video],video[data-asset-video]').forEach(v=>{"
         "if(v.__vs)return;v.__vs=1;const k=v.dataset.inlineVideo||v.dataset.assetVideo;"
         "window.__videoSrc(k).then(u=>{const play=v.autoplay||v.dataset.wantPlay;v.src=u;if(play)v.play().catch(()=>{})})});"
         "new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(n=>{if(n.nodeType===1){if(n.matches('video'))f(n.parentNode||document);f(n)}}))).observe(document.documentElement,{childList:true,subtree:true});"
         "document.addEventListener('DOMContentLoaded',()=>f(document));f(document)})();</script>\n")

# Insert before the first inline <script> of the body (the deck code).
i = html.find("<script>")
if i < 0:
    sys.exit("Geen <script> gevonden in index.html.")
html = html[:i] + ct + media_map + boot + html[i:]

out.write_text(html, encoding="utf-8")
print(f"{out}: {out.stat().st_size/1e6:.1f} MB, {len(videos)} video('s)")
