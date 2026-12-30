"""把 data/laws.json 列出的法律合成單一網頁 web/index.html。用法: python tools/build_web.py"""
import json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
J = lambda p: json.load(open(p, encoding="utf-8"))
O = lambda p, d: J(p) if os.path.exists(p) else d
laws, total, done, miss = [], 0, 0, []
metas = J("data/laws.json"); have = {m["pcode"] for m in metas}
extra = O("data/extra.plain.json", {})   # 尚未整部翻譯的相關法條譯文
plains = {c: O(f"data/{c}.plain.json", {}) for c in have}
for meta in metas:
    c = meta["pcode"]; law = {**J(f"data/{c}.json"), **meta}
    plain = O(f"data/{c}.plain.json", {}); law["sit"] = O(f"data/{c}.situations.json", []); law["his"] = O(f"data/{c}.history.json", None)
    nos = {a["no"] for a in law["articles"]}
    assert not set(plain) - nos and all(n in nos for s in law["sit"] for n in s["articles"]), c
    for a in law["articles"]:
        cl = a.pop("classes")
        a["para"] = ["show-number" in x for x in cl]
        a["lv"] = [int(x[5:9]) for x in cl]
        if a["no"] in plain:
            a["plain"] = plain[a["no"]]; assert len(a["plain"]) == len(a["lines"]), (c, a["no"]); done += 1
    if os.path.exists(f"data/{c}.rela.json"):
        R = J(f"data/{c}.rela.json"); T = O(f"data/{c}.doc_plain.json", {})
        for k, d in R["docs"].items():
            d["void"] = d["id"].startswith("廢"); d["id"] = d["id"].removeprefix("廢"); d.pop("kind")
            if k in T: d["tr"] = T[k]; assert len(d["tr"]) == len(d["text"]), k
            else: miss.append(f"{c} 判解 {k}")
        for k, d in R["laws"].items():
            pc, no = k.split("-", 1); t = plains.get(pc, {}).get(no) or extra.get(k)
            d["pc"] = pc
            if d["lines"] == ["（刪除）"]: t = None
            if t: d["tr"] = t; assert len(t) == len(d["lines"]), k
            elif d["lines"] != ["（刪除）"]: miss.append(f"{c} 相關法條 {k}")
            if pc in have: d.pop("lines")   # 原文網頁裡已經有，不重複存
        law["rela"] = R
    total += len(law["articles"]); laws.append(law)
blob = json.dumps(laws, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
html = open("tools/template.html", encoding="utf-8").read().replace("/*DATA*/null", blob)
os.makedirs("web", exist_ok=True)
open("web/index.html", "w", encoding="utf-8").write(html)
print(f"已產生 web/index.html：{len(laws)} 部 {total} 條，{done} 條有白話，{len(html.encode())/1e6:.1f} MB")
print("漏譯", len(miss), miss[:10])
