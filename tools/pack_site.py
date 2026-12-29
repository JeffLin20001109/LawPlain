"""產生可安裝、可離線的網頁版 dist/site/（GitHub Pages 用）。用法: python tools/pack_site.py"""
import hashlib, os, shutil, subprocess, sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
subprocess.run([sys.executable, "tools/build_web.py"], check=True)
R = lambda p: open(p, encoding="utf-8").read()
def W(p, s):
    with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(s)
html = R("web/index.html")
i, j = html.index("</head>"), html.rindex("</body>")
html = html[:i] + R("tools/site/head.html") + html[i:j] + R("tools/site/body.html") + html[j:]
out = "dist/site"; os.makedirs(out, exist_ok=True)
W(f"{out}/index.html", html)
h = hashlib.sha256(html.encode()).hexdigest()
sw = R("tools/site/sw.js"); assert sw.count("/*HASH*/") == 1
W(f"{out}/sw.js", sw.replace("/*HASH*/", h))
for f in ("manifest.webmanifest", "icon.svg", "icon-192.png", "icon-512.png", "icon-maskable.png"): shutil.copyfile(f"tools/site/{f}", f"{out}/{f}")
print("已產生", out, h)
