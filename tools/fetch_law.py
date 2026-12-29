"""抓全國法規資料庫某部法律的現行條文，存成 JSON，並核對有沒有漏抓。
用法: python fetch_law.py <pcode> <輸出.json> [CA 憑證檔]"""
import sys, re, json, ssl, html, urllib.request, datetime
sys.stdout.reconfigure(encoding="utf-8")
pcode, out = sys.argv[1], sys.argv[2]
ctx = ssl.create_default_context(cafile=sys.argv[3] if len(sys.argv) > 3 else None)
url = f"https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode={pcode}"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
page = urllib.request.urlopen(req, context=ctx, timeout=45).read().decode("utf-8")
txt = lambda t: html.unescape(re.sub(r"<[^>]+>", "", t)).strip()
sq = lambda t: re.sub(r"\s", "", t)
name = re.search(r"<title>\s*([^<]*?)-全國", page).group(1).strip()
date = re.search(r"(?:修正|公布)日期：?\s*(?:<[^>]+>\s*)*(民國[^<]+日)", page)
head = page[:page.index('class="law-reg-content"')]
notice = re.sub(r"\s+", " ", " ".join(txt(x) for x in re.findall(r">([^<]*(?:尚未生效|未定施行|施行日期)[^<]*)<", head))).strip()
content = page[page.index('class="law-reg-content"'):]
arts, path, warn = [], [], []
for m in re.finditer(r'<div class="h3 char-(\d+)"[^>]*>(.*?)</div>|<div class="col-no"[^>]*>(.*?)</div>\s*<div class="col-data"[^>]*>(.*?)(?=<div class="row"|<div class="h3 |\Z)', content, re.S):
    if m.group(1):
        lv = int(m.group(1)); path = [p for p in path if p[0] < lv] + [[lv, re.sub(r"\s+", " ", txt(m.group(2)))]]
        continue
    no = re.search(r"第\s*([\d\-]+)\s*條", txt(m.group(3))).group(1)
    ls = [(c, txt(t)) for c, t in re.findall(r'<div class="(line-[^"]*)"[^>]*>(.*?)</div>', m.group(4), re.S)]
    ls = [(c, t) for c, t in ls if t]
    art = re.search(r'<div class="law-article">(.*)', m.group(4), re.S)
    whole = sq(txt(art.group(1))) if art else ""
    if sq("".join(t for _, t in ls)) != whole[:len(sq("".join(t for _, t in ls)))] or not ls or len(whole) - len(sq("".join(t for _, t in ls))) > 0:
        warn.append(no)
    arts.append({"no": no, "path": [p[1] for p in path], "lines": [t for _, t in ls], "classes": [c for c, _ in ls]})
warn = [n for n in warn if n != arts[-1]["no"]]  # 最後一條後面接著頁尾，不列入
if len(arts) != content.count('class="col-no"'): sys.exit(f"{pcode} 條數不符 {len(arts)}/{content.count('col-no')}")
json.dump({"pcode": pcode, "name": name, "date": date.group(1) if date else "", "notice": notice, "source": url,
           "fetched": datetime.date.today().isoformat(), "articles": arts},
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(pcode, name, date.group(1) if date else "無日期", len(arts), "條", sum(len(l) for a in arts for l in a["lines"]), "字",
      "刪除", sum(len(a["lines"]) == 1 and "刪除" in a["lines"][0] and len(a["lines"][0]) < 8 for a in arts), "核對異常", warn[-5:], "註記", notice[:200] or "無")
