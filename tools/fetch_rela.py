"""抓條文的判例(J)、大法官解釋(C)、相關法條(L)頁面到 cache/，已抓過的不重抓。
用法: python fetch_rela.py <pcode> <編名，如 "第 一 編 總則"；全部用 ""> <CA 憑證檔>"""
import sys, re, json, ssl, html, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
pcode, part, ca = sys.argv[1:4]
ctx = ssl.create_default_context(cafile=ca); B = "https://law.moj.gov.tw/LawClass/"
def get(url, path):
    if os.path.exists(path): return open(path, encoding="utf-8").read()
    for i in range(3):
        try:
            h = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=30).read().decode("utf-8")
            if "全國法規資料庫" not in h: raise ValueError("內容不對")
            open(path, "w", encoding="utf-8").write(h); time.sleep(.3); return h
        except Exception as e: err = e; time.sleep(2)
    print("失敗", url, err, flush=True); return ""
def one(a):
    n = a["no"]; h = get(f"{B}LawSingle.aspx?pcode={pcode}&flno={n}", f"cache/{pcode}_{n}_S.html"); r = []
    for ty in sorted(set(re.findall(r"LawSingleRela\.aspx\?[^\"]*?ty=([A-Z])", h))):
        if get(f"{B}LawSingleRela.aspx?PCODE={pcode}&FLNO={n}&ty={ty}", f"cache/{pcode}_{n}_{ty}.html"): r.append(ty)
    return n, r
arts = [a for a in json.load(open(f"data/{pcode}.json", encoding="utf-8"))["articles"]
        if (not part or part in a["path"][:1]) and not (len(a["lines"]) == 1 and re.fullmatch(r"[（(]刪除[）)]", a["lines"][0]))]
cnt = {}
with ThreadPoolExecutor(3) as p:
    for i, (n, r) in enumerate(p.map(one, arts), 1):
        for t in r: cnt[t] = cnt.get(t, 0) + 1
        if i % 25 == 0: print(i, len(arts), cnt, flush=True)
print("完成", len(arts), cnt)
