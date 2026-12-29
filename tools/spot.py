"""抽查譯文：自動檢查＋否定詞比對＋隨機對照。用法: python spot.py <抽幾則> <job名>…"""
import sys, json, random, re, subprocess
sys.stdout.reconfigure(encoding="utf-8")
n = int(sys.argv[1]); random.seed(17)
for j in sys.argv[2:]:
    a = json.load(open(f"cache/job/{j}.json", encoding="utf-8")); b = json.load(open(f"cache/job/{j}.out.json", encoding="utf-8"))
    for t in ("check_job", "check_numbers"): print(j, subprocess.run([sys.executable, f"tools/{t}.py", j], capture_output=True, encoding="utf-8").stdout.strip()[-700:])
    W = r"[不無未非難莫免勿]|否認|否則"; V = r"[不無沒未非難免勿]|否認|否則"
    neg = sorted(((len(re.findall(W, "".join(a[k]))) - len(re.findall(V, "".join(b[k])))), k) for k in a if k in b)
    odd = [k for d, k in neg if abs(d) >= 3][:4]
    print("還不至於/為由，主張：", [k for k in b if re.search("還不至於|為由，主張", "".join(b[k])) and "為由" not in "".join(a[k])], "否定詞差異大：", odd)
    ks = odd + random.sample([k for k in a if k not in odd and 60 < sum(map(len, a[k])) < 330], n)
    for k in ks: print("#", k, "\n原", "/".join(a[k]), "\n譯", "/".join(b.get(k, ["缺"])))
