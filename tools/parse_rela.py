"""把 cache/ 的判例、大法官解釋、相關法條整理成 data/<pcode>.rela.json。用法: python parse_rela.py <pcode>"""
import sys, re, json, html, glob, unicodedata
sys.stdout.reconfigure(encoding="utf-8")
pc = sys.argv[1]
W = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in s)
clean = lambda t: re.sub("[\ue000-\uf8ff]", "□", html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\uf8f8", ""))   # 官網造字顯示不出來，標 □ 不猜
def unwrap(t):  # 官網每行固定寬度硬換行：滿行就接回去，短行才是真的分段
    out, prev = [], None
    for l in clean(t).replace("\r", "").split("\n"):
        if not l.strip(): continue
        x = l.strip()
        mid = out and out[-1][-1] not in "。：；」）"          # 句子還沒完，一定要接
        full = prev is not None and prev >= 60 and not re.match(r"\s{2,}|　", l)
        item = re.match(r"[（(][一二三四五六七八九十]+[）)]|[一二三四五六七八九十]+、|[甲乙丙丁]、", x)
        if out and (mid or re.fullmatch(r"[。」；，、）\s]+", x) or (full and not item)): out[-1] += x
        else: out.append(x)
        prev = W(l)
    return out
one = lambda t: re.sub(r"\s+", " ", clean(t)).strip()
docs, by = {}, {}
laws = {}
for f in sorted(glob.glob(f"cache/{pc}_*_[JCL].html"), key=lambda f: [int(x) for x in re.findall(r"\d+", f.split(pc)[1])]):
    no, ty = re.search(rf"{pc}_([\d\-]+)_(.)\.html", f).groups(); h = open(f, encoding="utf-8").read(); L = by.setdefault(no, {}).setdefault(ty, [])
    if ty in "JC":
        body = h[h.index('id="pnJudge"'):]
        for r in re.findall(r"<tr>(.*?)</tr>", body, re.S):
            kv = {one(a).rstrip("："): b for a, b in re.findall(r'<div class="col-th">(.*?)</div>\s*<div class="col-td[^"]*">(.*?)</div>', r, re.S)}
            idk = next(k for k in kv if "字號" in k); dk = next(k for k in kv if "日期" in k)
            tx = [k for k in kv if k not in (idk, dk)]
            k = one(kv[idk]); text = [p for x in tx for p in unwrap(kv[x])]
            url = html.unescape(re.search(r'href="([^"]+)"', kv[idk]).group(1))
            i = 1; key = k   # 同一字號可能有多則不同要旨
            while key in docs and docs[key]["text"] != text: i += 1; key = f"{k}（{i}）"
            docs[key] = {"ty": ty, "id": k, "date": one(kv[dk]), "kind": tx, "text": text, "url": "https://law.moj.gov.tw" + url}; L.append(key)
        assert len(L) == len(re.findall("字號：", body)), f
    else:
        body = re.sub(r"<br\s*/?>\s*(?=</div>)", "", h[h.index('id="pnLaw"'):])   # 有的條文結尾多一個 <br>
        for m in re.finditer(r'id="hlkName"[^>]*pcode=([A-Z]\d+)"[^>]*>(.*?)</a>|flno=([\d\-]+)"[^>]*>第[^<]*</a></div>\s*<div class="col-data">(.*?)</div></div>\s*</div>', body, re.S):
            if m.group(1): cur, name = m.group(1), one(m.group(2)); continue
            ls = [clean(x).strip() for x in re.findall(r'<div class="line-[^"]*">(.*?)</div>', m.group(4) + "</div>", re.S)]
            k = f"{cur}-{m.group(3)}"; laws[k] = {"law": name, "no": m.group(3), "lines": [x for x in ls if x]}; L.append(k)
        assert len(L) == body.count('class="col-no"'), (f, len(L), body.count('class="col-no"'))
json.dump({"docs": docs, "laws": laws, "by": by}, open(f"data/{pc}.rela.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for t in "JC":
    d = [x for x in docs.values() if x["ty"] == t]; print(t, len(d), "則", sum(len("".join(x["text"])) for x in d), "字", {k for x in d for k in x["kind"]})
print("相關法條", len(laws), "條", sum(len("".join(x["lines"])) for x in laws.values()), "字", "空白", [k for k, x in laws.items() if not x["lines"]], "空判解", [k for k, x in docs.items() if not x["text"]])
from collections import Counter; print(Counter(k.split("-")[0] + v["law"] for k, v in laws.items()).most_common(40))
