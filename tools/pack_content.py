"""產生網頁，並準備 App 用的內容。用法: python tools/pack_content.py <版本整數> <GitHub 擁有者/專案>
dist/version.json＋dist/content-<版本>.html.gz：上傳到 release「content」（熱更新）
android/app/src/main/assets/：打包進 APK 的內建版"""
import gzip, hashlib, json, os, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); os.chdir(ROOT)
MIN_SHELL = 1   # 網頁需要新版 App 才能用時，改成該 App 的 versionCode
version, repo = int(sys.argv[1]), sys.argv[2]
subprocess.run([sys.executable, "tools/build_web.py"], check=True)
html = open("web/index.html", "rb").read()
name = f"content-{version}.html.gz"
manifest = json.dumps({"version": version, "sha256": hashlib.sha256(html).hexdigest(), "size": len(html), "minShell": MIN_SHELL,
                       "url": f"https://github.com/{repo}/releases/download/content/{name}"})
os.makedirs("dist", exist_ok=True); os.makedirs("android/app/src/main/assets", exist_ok=True)
open(f"dist/{name}", "wb").write(gzip.compress(html, 9, mtime=0))
open("dist/version.json", "w").write(manifest)
open("android/app/src/main/assets/index.html", "wb").write(html)
open("android/app/src/main/assets/version.json", "w").write(manifest)
print(manifest, os.path.getsize(f"dist/{name}"))
