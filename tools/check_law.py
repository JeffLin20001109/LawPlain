"""檢查條文白話：鍵、行數、數字、刑度與程序用語、頓號、殘留文言「者」。用法: python tools/check_law.py <job…>（讀 cache/job/X.json 與 X.out.json）"""
import json,re,sys
sys.stdout.reconfigure(encoding='utf-8')
D={c:i for i,c in enumerate('零一二三四五六七八九')}
def cn(s):
    t=n=0;w=0
    for c in s:
        if c in D:n=D[c]
        elif c=='萬':w=(t+n)*10000;t=n=0
        else:t+=(n or 1)*{'十':10,'百':100,'千':1000}[c];n=0
    return w+t+n
SK=r'第三人|公眾|二分之一|三分之[一二]|百分之|[一二三四五]親等|之一(?!條)|一部|全部|同一|一定|一切|一併|唯一'
def src(s):
    s=re.sub('零點二五','0.25',s);s=re.sub('零點零五','0.05',s)
    m=re.match('([一二三四五六七八九十]+)、',s);h=[cn(m[1])] if m else [];s=s[m.end():] if m else s
    s=re.sub(r'第([零一二三四五六七八九十百]+)條之一',r'第\1條之壹',s)
    dec=re.findall(r'0\.\d+',s);f=re.findall('[二三]分之[一二]',s)
    s=re.sub(SK,'',s).replace('壹','一')
    return sorted(h+[cn(x) for x in re.findall('[零一二三四五六七八九十百千萬]+',s) if x not in('萬','千')]),dec,f
def out(s):
    m=re.match(r'(\d+)\. ',s);h=[int(m[1])] if m else [];s=s[m.end():] if m else s
    dec=re.findall(r'0\.\d+',s);s=re.sub(r'0\.\d+','',s).replace(',','')
    s=re.sub(r'(\d+) 萬 (\d+)',lambda m:str(int(m[1])*10000+int(m[2])),s);s=re.sub(r'(\d+) 萬',lambda m:str(int(m[1])*10000),s)
    f=re.findall('[二三]分之[一二]',s)
    return sorted(h+[int(x) for x in re.findall(r'\d+',s)]),dec,f
KEY=['有期徒刑','無期徒刑','死刑','拘役','罰金','以上','以下','未滿','告訴乃論','但','故意','過失',
'法官','法院','審判長','受命法官','受託法官','檢察官','檢察事務官','司法警察官','被告','犯罪嫌疑人','自訴人','告訴人','辯護人','代理人','輔佐人','被害人','證人','鑑定人','通譯','書記官',
'訊問','詢問','詰問','羈押','拘提','逮捕','傳喚','搜索','扣押','具保','責付','限制住居','裁定','判決','上訴','抗告','送達','撤回','駁回','撤銷','不得','準用','視為','推定','不在此限','為限','必要','正當理由',
'原告','當事人','聲請','聲明','廢棄','捨棄','認諾','自認','訴訟代理人','法定代理人','參加人','擔保','假執行','假扣押','假處分','不變期間','言詞辯論','釋明','異議','和解','調解','再審',
'執行法院','執行名義','執達員','查封','扣押','拍賣','變賣','拍定人','債權人','債務人','第三人','點交','分配','承受','管收','拘提']
n=0
for job in sys.argv[1:]:
    A=json.load(open(f'cache/job/{job}.json',encoding='utf-8'));T=json.load(open(f'cache/job/{job}.out.json',encoding='utf-8'))
    print('##',job,'缺',[k for k in A if k not in T],'多',[k for k in T if k not in A],len(T))
    for k in A:
        x,y=A[k],T.get(k,[])
        if len(x)!=len(y):print(k,'行數',len(x),len(y));n+=1;continue
        for i,(p,q) in enumerate(zip(x,y)):
            if not q.strip() or '\n' in q:print('空白或換行',k,i);n+=1
            if src(p)!=out(q):print('數字',k,i,src(p),out(q),'\n ',p,'\n ',q);n+=1
            d=[f'{w}{p.count(w)}→{q.count(w)}' for w in KEY if p.count(w)!=q.count(w)]
            g=lambda s:len(re.findall('(?<![不取所獲始])得(?![以到出知])',s))+len(re.findall('得以|(?<!不)可以',s))
            h=lambda s:len(re.findall('(?<![相反適對因])應(?!用)',s))
            if g(p)>g(q):d.append(f'得{g(p)}→{g(q)}')
            if h(p)!=h(q):d.append(f'應{h(p)}→{h(q)}')
            if d:print('詞',k,i,' '.join(d),'|',p[:50],'|',q[:60])
            if re.search('者',re.sub('或者|記者|使用者|持有者','',q)):print('者',k,i,q[:60])
            if not .75<len(q)/len(p)<1.7:print('長度',k,i,len(p),len(q))
print('數字或格式不符',n,'（「詞」「者」「長度」是提示，要逐一對原文判斷）')
