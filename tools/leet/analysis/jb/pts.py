import json,re,collections
R=json.load(open('tab.json')); R=R[:len(R)//2]; y=None; O=[]; last=0; yrs=['2009예']+[str(k) for k in range(2009,2026)]; yi=0
for pg in R:
    for t in [pg]:
        for r in t:
            c=[re.sub(r'\s+',' ',x) for x in r]
            if len(c)<6: c+=['']*(6-len(c))
            if re.fullmatch(r'\d{1,2}',c[0]):
                n=int(c[0])
                if n<last: yi+=1
                last=n; O.append(dict(y=yrs[yi],n=n,f=c[1],k=c[2],p=c[3],s=c[4],d=c[5]))
            elif O and any(c[1:5]): O[-1]['p']+=' '+c[3]; O[-1]['s']+=' '+c[4]
json.dump(O,open('pts.json','w'),ensure_ascii=False,indent=0)
print(len(O),collections.Counter(o['y'] for o in O)); print(collections.Counter(o['f'] for o in O).most_common(14)); print(collections.Counter(o['d'][:1] for o in O)); print(collections.Counter(w.strip() for o in O for w in re.split(r'[,/]',o['k'])).most_common(45))
