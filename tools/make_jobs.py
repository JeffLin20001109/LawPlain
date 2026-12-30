"""把 data/<pcode>.rela.json 中還沒翻的判解與相關法條分成工作檔，已在其他法律翻過的（內文相同）直接沿用。
用法: python tools/make_jobs.py <pcode> <前綴，如民訴 f> <份數>
輸出 cache/job/<前綴>NN.json、law<前綴>1.json、<前綴>dup.json（內文重複：{重複鍵: 已翻鍵}）"""
import json,sys,os,glob
sys.stdout.reconfigure(encoding='utf-8')
pc,pre,N=sys.argv[1],sys.argv[2],int(sys.argv[3])
J=lambda p:json.load(open(p,encoding='utf-8'))
W=lambda o,p:json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
R=J(f'data/{pc}.rela.json');D=R['docs'];have={}
for f in glob.glob('data/*.doc_plain.json'):
    c=os.path.basename(f).split('.')[0];t=J(f);r=J(f'data/{c}.rela.json')['docs']
    for k in t: have[tuple(r[k]['text'])]=t[k]
done={};dup={};todo={};seen={}
for k,v in D.items():
    t=tuple(v['text'])
    if t in have: done[k]=have[t]
    elif t in seen: dup[k]=seen[t]
    else: seen[t]=k;todo[k]=v['text']
size=lambda d:sum(len(x) for v in d.values() for x in v)
jobs=[{} for _ in range(N)];c=0;tot=size(todo)
for k,v in todo.items(): jobs[min(N-1,c*N//tot)][k]=v;c+=sum(map(len,v))
for i,j in enumerate(jobs,1): W(j,f'cache/job/{pre}{i:02}.json');print(f'{pre}{i:02}',len(j),size(j))
have_laws={m['pcode'] for m in J('data/laws.json')};ex=J('data/extra.plain.json');need={}
for k,v in R['laws'].items():
    c,no=k.split('-',1);p=f'data/{c}.plain.json'
    if c==pc or k in ex or v['lines']==['（刪除）'] or (c in have_laws and os.path.exists(p) and no in J(p)): continue
    need[k]=v['lines']
W(need,f'cache/job/law{pre}1.json');W(done,f'data/{pc}.doc_plain.json');W(dup,f'cache/job/{pre}dup.json')
print('判解',len(D),'沿用',len(done),'重複',len(dup),'待翻',len(todo),tot,'字；相關法條',len(R['laws']),'待翻',len(need),size(need),'字')
