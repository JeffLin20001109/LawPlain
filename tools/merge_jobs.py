"""把 cache/job/*.out.json 併入 data/<pcode>.doc_plain.json 與 data/extra.plain.json，段數不符就中止。用法: python merge_jobs.py <pcode> <判解 job 前綴，如民法 d、刑法 c>"""
import sys, json, glob, os
sys.stdout.reconfigure(encoding="utf-8")
pc, pre = sys.argv[1:3]; J = lambda p: json.load(open(p, encoding="utf-8"))
for name, out in ((pre, f"data/{pc}.doc_plain.json"), ("law", "data/extra.plain.json")):
    d = J(out) if os.path.exists(out) else {}
    for f in sorted(glob.glob(f"cache/job/{name}*[0-9].json")):
        if os.path.basename(f).count(".") > 1: continue  # 分批稿
        a = J(f); b = J(f.replace(".json", ".out.json"))
        assert set(a) == set(b), (f, set(a) ^ set(b))
        for k in a: assert len(a[k]) == len(b[k]) and all(x.strip() for x in b[k]), k
        d.update(b)
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print(out, len(d))
