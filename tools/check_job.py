"""檢查判解譯文：鍵、段數、阿拉伯／國字數字是否一致。用法: python check_job.py <job名>"""
import sys, json, re, importlib.util, os, io, contextlib
sys.stdout.reconfigure(encoding="utf-8")
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_translation.py"), encoding="utf-8").read()
ns = {"__name__": "x"}; exec(compile(src[:src.index("src = {")], "c", "exec"), ns)
n = sys.argv[1]; a = json.load(open(f"cache/job/{n}.json", encoding="utf-8")); b = json.load(open(f"cache/job/{n}.out.json", encoding="utf-8")); bad = 0
print("缺", [k for k in a if k not in b], "多", [k for k in b if k not in a])
for k in a:
    if k not in b: continue
    if len(a[k]) != len(b[k]): print(k, "段數", len(a[k]), len(b[k])); bad += 1; continue
    for i, (x, y) in enumerate(zip(a[k], b[k])):
        big = lambda v: {z for z in v if not isinstance(z, int) or z > 10}
        p, q = big(ns["nums_src"](x)), big(ns["nums_out"](y)) | big(ns["nums_src"](y))
        if p - q or not .7 < len(y) / len(x) < 2: print(f"{k} 段{i}：缺數字 {sorted(p-q, key=str)} 長度 {len(x)}→{len(y)}"); bad += 1
print(f"{len(b)}／{len(a)} 則，可疑 {bad} 處")
