import json,re,sys
sys.stdout.reconfigure(encoding='utf-8')
W=['某甲','某乙','某丙','上訴人','被告','被害人','告訴人','自訴人','行為人','原審','第一審','檢察官']
for j in sys.argv[1:]:
    a=json.load(open(f'cache/job/{j}.json',encoding='utf-8'));b=json.load(open(f'cache/job/{j}.out.json',encoding='utf-8'))
    for k in a:
        for i,(x,y) in enumerate(zip(a[k],b[k])):
            d=[(w,x.count(w),y.count(w)) for w in W if x.count(w)!=y.count(w)]
            if d: print('##',j,k,i,d,'\n原',x,'\n譯',y)
