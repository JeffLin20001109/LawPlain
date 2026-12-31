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
def ar(s):   # 說明文字：數字改阿拉伯數字、補空格，「定之」等改白話
    s = re.sub(f"({D})(個月|年|月|日)", lambda m: f" {cn(m[1])} {m[2]}", s)
    s = re.sub(r"第([\d、～-]*\d)", r"第 \1", s); s = re.sub(r"(?<=\d)(?=條|項|款|章|節|（第)", " ", s); s = re.sub(r"條之(\d+)第", r"條之 \1 第", s)
    for a, b in (("另定之", "另外規定"), ("定之", "規定"), ("（ ", "（"), ("修正條文定自", "修正條文，定自"), ("條修正條文", "條的修正條文"), ("條之規定", "條的規定"),
                 ("修正之條文", "修正的條文"), ("之施行日期", "的施行日期"), ("於施行之日施行", "在施行之日施行"), ("施行定自", "施行；定自"), ("之權責事項", "的權責事項")): s = s.replace(a, b)
    return s.replace("條條文", "條條文").strip()
def lst(s, old):   # 條號清單；官網漏打頓號而黏在一起的號碼，依條號上限拆開。old＝之後整部重新修正過，當時的條號不必存在於現行條文
    r = []
    for x in s.split("、"):
        if re.fullmatch(r"\d+", x) and int(x) > max(top, 1300):
            k = len(x) // 2; assert len(x) % 2 == 0 and x[:k] in arts and x[k:] in arts, x
            print("官網漏頓號，拆開", x, "→", x[:k], x[k:]); r += [x[:k], x[k:]]
        else: r.append(x)
    for x in r:
        for y in x.split("～"):
            assert re.fullmatch(r"\d+(-\d+)?", y), x
            if not old and y not in arts: print("  ！現行沒有這一條", no, y)
    return r
VERB = "修正公布|修正|增訂公布|增訂|刪除公布|刪除|制定公布"
GOV = "行政院|司法院|考試院"
out = []; bad = []; old = False
for no, body in re.findall(r"(?ms)^ *(\d+)\. ?(中華民國.*?)(?=^ *\d+\. ?中華民國|\Z)", page):
    raw = re.sub(r"[ \t]*\n[ \t]*", "", body.strip())
    ev, src, seen_all = [], [], False
    for s in re.split(f"(?=中華民國{D}年{D}月{D}日(?:總統|國民政府|{GOV}))", re.sub(r"\s", "", raw)):
        if not s: continue
        g = re.match(f"中華民國({D})年({D})月({D})日({GOV}).*?號(令發布：?|令|函|公告)(.*)$", s)
        if g:   # 行政院等另外發布的施行日或管轄變更，附在同一筆後面
            src.append(g[6]); text = f"{cn(g[1])} 年 {cn(g[2])} 月 {cn(g[3])} 日{g[4]}{g[5][:1] if g[5] != '公告' else '公告'}：{ar(g[6])}"
            if g[5] == "公告": assert "管轄" in g[6]; ev[-1].setdefault("etc", []).append(["管轄", text])
            else: assert "施行" in g[6], g[6]; ev[-1]["eff"].append(text)
            continue
        m = re.match(f"中華民國({D})年({D})月({D})日(?:總統.*?令(?=公布|{VERB}|定)|總統|國民政府令?)(.*)$", s); assert m, s
        e = {"date": f"民國 {cn(m[1])} 年 {cn(m[2])} 月 {cn(m[3])} 日", "do": [], "other": [], "eff": []}; t = m[4]; etc = []
        def paren(z):
            src.append(z[1]); etc.append(["名稱", z[1]] if "名稱" in z[1] else ["備註", ar(z[1])]); return ""
        t = re.sub("（((?:原名稱|中華民國[^（）]*三讀)[^（）]*)）", paren, t)
        for a, b in (("條文、並增訂", "條文；並增訂"), ("條文註：", "條文；註："), ("條：依", "條；依")): t = t.replace(a, b)
        t = re.sub("^公布增訂", "增訂公布", t)
        for c in t.split("；"):
            c = re.sub(r"^並(?=自|增|刪)", "", c); z = re.match(VERB, c)
            if not z: assert "施行" in c, ("沒歸類", no, c); src.append(c); e["eff"].append(ar(re.sub("^令?公布", "", c))); continue
            c, _, tail = re.sub("條文(?=自[^；]*施行$)", "條文，", c).partition("，")
            if tail:
                src.append(tail); tail = re.sub("^並", "", tail)
                if "更正" in tail: etc.append(["更正", ar(tail)])
                else: assert "施行" in tail, ("沒歸類", no, tail); e["eff"].append(ar(tail))
            v = z[0][:2]; c = c[len(z[0]):]; src.append(c)
            q = re.fullmatch(r"(名稱及)?(.*編)?全文(\d+)條(?:條文)?(、.*)?", c)
            if q:
                if v == "制定": e["do"].append(["制定", re.sub(r"全文(\d+)條", r"全文 \1 條", c)])
                else: assert not q[2] and not q[4]; seen_all = True; e["do"].append(["全文修正", ("名稱及" if q[1] else "") + f"全文 {q[3]} 條"])
                continue
            if v == "制定" or re.search(r"條第\d+項條文$", c): e["do"].append([v, ar(re.sub("條文$", "", c))]); continue
            for p in re.split(r"(?:及|暨)(?=第)|(?:(?<=名)|(?<=次)|(?<=文)|(?<=之一))、(?=第)", c):
                q = re.fullmatch(r"第?([\d、～-]+)條?條?文?", p)
                if q:
                    same = [x for x in e["do"] if x[0] == v]   # 同一次分兩段寫的同類條號合在一起
                    if same: same[0][1] += lst(q[1], old)
                    else: e["do"].append([v, lst(q[1], old)])
                else: assert re.search("(名|之一|節次)$", p), ("沒歸類", no, p); e["other"].append(f"{v}{ar(p)}")
        if etc: e["etc"] = etc
        ev.append(e)
    # 原文「令」之後的數字，必須和有歸類的內容完全相同
    body2 = "".join(re.sub(f"^中華民國{D}年{D}月{D}日(?:(?:{GOV}).*?號(?:令發布|令|函|公告)|總統.*?令(?=公布|{VERB}|定)|總統|國民政府令?)", "", s) for s in re.split(f"(?=中華民國{D}年{D}月{D}日(?:總統|國民政府|{GOV}))", re.sub(r"\s", "", raw)))
    keep = lambda s: sorted(re.findall(r"\d+|" + D, s))
    if keep(body2) != keep("|".join(src)): bad.append((no, set(keep(body2)) ^ set(keep("|".join(src)))))
    done = "|".join([l if isinstance(l, str) else "、".join(l) for e in ev for _, l in e["do"]] + [x for e in ev for x in e["other"] + e["eff"]] + [x[1] for e in ev for x in e.get("etc", [])])
    n1 = sorted(re.findall(r"\d+", re.sub(r"\d+ (個月|年|月|日)", "", done))); n0 = sorted(re.findall(r"\d+", body2))
    if n1 != n0 and "993994" not in body2: bad.append((no, "條號數字", set(n1) ^ set(n0), len(n0), len(n1)))
    h = {"no": int(no), "ev": ev, "raw": raw}
    if old: h["old"] = True
    old = old or seen_all; out.append(h)
assert [h["no"] for h in out] == list(range(len(out), 0, -1)), [h["no"] for h in out]
sq = lambda s: [int(x) for x in re.findall(r"\d+", s)]
print(pc, law["name"], len(out), "筆；數字不符", bad, "；最近一次與法規日期相同", sq(out[0]["ev"][0]["date"]) == sq(law["date"]))
# 用現行條文反查：每個「之幾」條號都該出現在增訂、每個（刪除）都該出現在刪除
order = list(arts)
def exp(x):
    if "～" not in x: return [x]
    a, b = x.split("～"); r = order[order.index(a): order.index(b) + 1]
    return r if "-" in b else [n for n in r if "-" not in n]   # 整數範圍不確定含不含「之幾」，反查時只算整數條
S = {v: {n for h in out if not h.get("old") for e in h["ev"] for k, l in e["do"] if k == v and not isinstance(l, str) for x in l
         if x.split("～")[0] in arts and x.split("～")[-1] in arts for n in exp(x)} for v in ("修正", "增訂", "刪除")}
print("  增訂查無", [n for n in arts if "-" in n and n not in S["增訂"]], "刪除查無", [n for n, l in arts.items() if l == ["（刪除）"] and n not in S["刪除"]],
      "寫刪除但現行仍有", [n for n in S["刪除"] if arts[n] != ["（刪除）"]])
json.dump({"source": url, "fetched": datetime.date.today().isoformat(), "items": out}, open(f"data/{pc}.history.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if len(sys.argv) > 3:
    for h in out:
        for e in h["ev"]: print(h["no"], "舊" if h.get("old") else "", e["date"], "｜", "；".join(f"{v} {l if isinstance(l, str) else '、'.join(l)}" for v, l in e["do"]), "｜", e["other"], "｜", e["eff"], "｜", e.get("etc", ""))
