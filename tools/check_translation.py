"""機械檢查譯文：行數一致、數字與條號不漏不多。用法: python check_translation.py <原文.json> <譯文.json> [...]
只列出可疑處，語意仍需另外審。"""
import sys, re, json
sys.stdout.reconfigure(encoding="utf-8")
D = {c: i for i, c in enumerate("零一二三四五六七八九")}
def cn(s):
    total = sec = num = 0
    for c in s:
        if c in D: num = D[c]
        elif c in "十百千": sec += (num or 1) * {"十":10,"百":100,"千":1000}[c]; num = 0
        elif c == "萬": total += (sec + num) * 10000; sec = num = 0
    return total + sec + num
def body(s):
    s = re.sub(r"^[一二三四五六七八九十]+、|^\d+\. ", "", s)
    s = s.replace("二分之一", "½").replace("三分之二", "⅔")
    s = re.sub(r"(?<=\d),(?=\d)", "", s).replace("四分之三", "¾").replace("四分三", "¾").replace("三分二", "⅔").replace("十分之一", "⅒").replace("十分一", "⅒")
    s = re.sub(r"第三人|一定|一切|同屬於一人|各一方|之一方|的一方|[一二三四五六七八九十]+親等|十字|十字架|一人(?!以)|之前一日|的前一日|相當[^，。]*前一日|次日", "", s)
    return re.sub(r"前[二三兩][項款條]|以上兩[類項款]", "", s)  # 相對引用兩邊都不計
def nums_src(s):
    s = re.sub(r"第?[一二兩三]者|之一(?![條])|一方|任一|同一|一併|一次", "", body(s))
    r = re.findall(r"[零一二三四五六七八九十百千萬]+", s)
    return sorted([cn(x) for x in r if x != "萬" and x != "千"] + re.findall("[½⅔¾⅒]", s), key=str)
def nums_out(s):
    s = re.sub(r"之一(?![條])|任一|同一|一方|一併|一次", "", body(s))
    a = [int(n) * (10000 if w else 1) for n, w in re.findall(r"(\d+)\s*(萬)?", s)]
    return sorted(a + re.findall("[½⅔¾⅒]", s), key=str)
src = {a["no"]: a["lines"] for a in json.load(open(sys.argv[1], encoding="utf-8"))["articles"]}
tr = {}
for f in sys.argv[2:]: tr.update(json.load(open(f, encoding="utf-8")))
bad = 0
for no in src:
    if no not in tr: print(f"第 {no} 條：沒有譯文"); bad += 1; continue
    if len(src[no]) != len(tr[no]): print(f"第 {no} 條：行數 {len(src[no])} → {len(tr[no])}"); bad += 1; continue
    for i, (a, b) in enumerate(zip(src[no], tr[no])):
        if nums_src(a) != nums_out(b): print(f"第 {no} 條 行{i}：數字 {nums_src(a)} → {nums_out(b)}\n  原 {a}\n  譯 {b}"); bad += 1
        if "等" in re.sub("等級|平等|等於", "", b) and "等" not in re.sub("等級|平等", "", a): print(f"第 {no} 條 行{i}：譯文多了「等」"); bad += 1
print(f"譯文 {len(tr)}／{len(src)} 條，可疑 {bad} 處")
