"""抓官網「沿革」頁，整理成 data/<pcode>.history.json：每次制定／修正的日期、修正／增訂／刪除的條文、其他變動、施行日，並附官網原文。
有任何一段文字沒有歸類就中止，避免漏掉。用法: python tools/fetch_history.py <pcode> <CA 憑證檔>"""
import sys, re, json, ssl, html, os, urllib.request, datetime
sys.stdout.reconfigure(encoding="utf-8")
pc, ca = sys.argv[1:3]; path = f"cache/his_{pc}.html"
url = f"https://law.moj.gov.tw/LawClass/LawHistory.aspx?pcode={pc}"
if not os.path.exists(path):
    b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60, context=ssl.create_default_context(cafile=ca)).read().decode()
    open(path, "w", encoding="utf-8").write(b)
law = json.load(open(f"data/{pc}.json", encoding="utf-8")); arts = {a["no"]: a["lines"] for a in law["articles"]}
top = max(int(n.split("-")[0]) for n in arts)
page = re.sub(r"<script.*?</script>", "", open(path, encoding="utf-8").read(), flags=re.S)
page = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</(p|div|tr|li|pre)>", "\n", page))).replace("\u3000", " ")
page = page[page.index("請詳見沿革") + 5:]; page = page[:page.index("\n                    :::")]
def cn(s):
    t = n = 0
    for c in s:
        if c in "十百千": t += (n or 1) * {"十": 10, "百": 100, "千": 1000}[c]; n = 0
        else: n = "零一二三四五六七八九".index(c)
    return t + n
D = "[零一二三四五六七八九十百]+"
def ar(s):   # 施行日文字：數字改阿拉伯數字、補空格，句尾「定之」改白話
    s = re.sub(f"({D})(個月|年|月|日)", lambda m: f" {cn(m[1])} {m[2]}", s)
    s = re.sub(r"第([\d～-]+)條", r"第 \1 條", s).replace("另定之", "另外規定").replace("以命令定之", "以命令規定")
    return s.replace("（ ", "（").replace("修正條文定自", "修正條文，定自").replace("條修正條文", "條的修正條文").replace("條之規定", "條的規定").replace("修正之條文", "修正的條文").strip()
def lst(s):   # 條號清單；官網漏打頓號而黏在一起的號碼，依條號上限拆開
    r = []
    for x in s.split("、"):
        if re.fullmatch(r"\d+", x) and int(x) > top:
            k = len(x) // 2; assert len(x) % 2 == 0 and x[:k] in arts and x[k:] in arts, x
            print("官網漏頓號，拆開", x, "→", x[:k], x[k:]); r += [x[:k], x[k:]]
        else: r.append(x)
    for x in r:
        for y in x.split("～"): assert y in arts, ("沒有這一條", x)
    return r
out = []
for no, body in re.findall(r"(?ms)^ *(\d+)\. ?(中華民國.*?)(?=^ *\d+\. ?中華民國|\Z)", page):
    raw = re.sub(r"[ \t]*\n[ \t]*", "", body.strip())
    ev = []
    for s in re.split(r"(?=中華民國[^，；]{5,20}日(?:總統|國民政府))", raw):
        if not s: continue
        t = re.sub(r"\s", "", s)
        m = re.match(f"中華民國({D})年({D})月({D})日(?:總統.*?令|國民政府)(.*)$", t); assert m, t
        e = {"date": f"民國 {cn(m[1])} 年 {cn(m[2])} 月 {cn(m[3])} 日", "do": [], "other": [], "eff": []}; rest = m[4]
        for c in re.split(r"；|(?<!修正條文)，(?=並?自)", rest):
            c = re.sub(r"^並(?=自|增|刪)", "", c)
            if re.search("施行日期|施行$|定自.*施行", c): e["eff"].append(ar(re.sub("^令?公布", "", c))); continue
            z = re.fullmatch(r"制定公布(.+編)全文(\d+)條", c)
            if z: e["do"].append(["制定", re.sub(r"全文(\d+)條", r"全文 \1 條", f"{z[1]}全文 {z[2]} 條")]); continue
            z = re.match("(修正公布|修正|增訂公布|增訂|刪除)", c); assert z, ("沒歸類", c)
            v = z[1][:2]; c = c[len(z[1]):]
            for p in re.split(r"(?:及|暨)(?=第)|、(?=第)", c):
                q = re.fullmatch(r"第([\d、～-]+)條條?文?", p)
                if q:
                    same = [x for x in e["do"] if x[0] == v]   # 同一次分兩段寫的同類條號合在一起
                    if same: same[0][1] += lst(q[1])
                    else: e["do"].append([v, lst(q[1])])
                else: assert re.search("(名|之一)$", p), ("沒歸類", p); e["other"].append(f"{v}{p}")
        ev.append(e)
    out.append({"no": int(no), "ev": ev, "raw": raw})
assert [h["no"] for h in out] == list(range(len(out), 0, -1)), [h["no"] for h in out]
# 用現行條文反查：每個「之幾」條號都該出現在增訂、每個（刪除）都該出現在刪除
order = list(arts)
def exp(x):
    if "～" not in x: return [x]
    a, b = x.split("～"); r = order[order.index(a): order.index(b) + 1]
    return r if "-" in b else [n for n in r if "-" not in n]   # 整數範圍不確定含不含「之幾」，反查時只算整數條
S = {v: {n for h in out for e in h["ev"] for k, l in e["do"] if k == v and v != "制定" for x in l for n in exp(x)} for v in ("修正", "增訂", "刪除")}
print("增訂查無", [n for n in arts if "-" in n and n not in S["增訂"]], "刪除查無", [n for n, l in arts.items() if l == ["（刪除）"] and n not in S["刪除"]],
      "寫刪除但現行仍有", [n for n in S["刪除"] if arts[n] != ["（刪除）"]])
json.dump({"source": url, "fetched": datetime.date.today().isoformat(), "items": out}, open(f"data/{pc}.history.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for h in out:
    for e in h["ev"]: print(h["no"], e["date"], "｜", "；".join(f"{v} {l if isinstance(l, str) else '、'.join(l)}" for v, l in e["do"]), "｜", e["other"], "｜", e["eff"])
