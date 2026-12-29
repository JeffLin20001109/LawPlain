"""逐段比對所有數字（國字、全形、阿拉伯都換成整數）的出現次數，抓抄錯的字號、日期、金額。用法: python check_numbers.py <job名>…"""
import sys, re, json, unicodedata
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
D = {c: i for i, c in enumerate("〇一二三四五六七八九")}; D["○"] = D["零"] = 0; D["兩"] = 2
def cn(s):
    if not re.search("[十百千萬億]", s): return int("".join(str(D[c]) for c in s))
    tot = sec = n = 0
    for c in s:
        if c in D: n = D[c]
        elif c in "十百千": sec += (n or 1) * {"十": 10, "百": 100, "千": 1000}[c]; n = 0
        else: tot = (tot + sec + n) * {"萬": 10**4, "億": 10**8}[c]; sec = n = 0
    return tot + sec + n
def nums(t):
    t = unicodedata.normalize("NFKC", t.replace("○", "〇")); t = re.sub(r"(?<=\d),(?=\d{3})", "", t); t = re.sub(r"(?<=\d) (?=\d)", " ", t)
    t = re.sub(r"(\d+) ?萬", lambda m: str(int(m[1]) * 10000), t)
    r = [int(x) for x in re.findall(r"\d+", t)]
    r += [cn(x) for x in re.findall(r"[〇零一二三四五六七八九十百千萬億]+", t) if re.search("[〇零一二三四五六七八九十]", x)]
    return Counter(x for x in r if x > 10)
n = 0
for j in sys.argv[1:]:
    a = json.load(open(f"cache/job/{j}.json", encoding="utf-8")); b = json.load(open(f"cache/job/{j}.out.json", encoding="utf-8"))
    for k in a:
        for i, (x, y) in enumerate(zip(a[k], b[k])):
            p, q = nums(x), nums(y)
            if p != q: n += 1; print(j, k, i, "少", dict(p - q), "多", dict(q - p))
print("不一致", n)
