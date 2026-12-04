import json
allw=json.load(open('words.json'))
SEL=[0,1,5,6,10,11,12,13,14,15,18,21,25,26,27,29,30,39,40,41,48,49]
for i,w in enumerate(allw): w['i']=i
words=[w for w in allw if w['seg'] in SEL]
# end on 'slepě.'
k=[j for j,w in enumerate(words) if w['seg']==49 and w['w']=='slepě,'][0]; words=words[:k+1]; words[-1]['w']='slepě.'
# --- captions
caps=[]; cur=[]
def flush():
    global cur
    if cur: caps.append(cur); cur=[]
CLING={'v','u','s','k','a','i','o','z','na','do','že','to','je','se','si','mi','ten','ty','tu','by','jak','aby','pro','od','jsem','můj','moje','moji','těch','těma','co','kde','ale','nebo','jako','když'}
for i,w in enumerate(words):
    chars=sum(len(x['w'])+1 for x in cur)
    if cur and (len(cur)>=4 or chars+len(w['w'])>22 or (w['emph'] and any(x['emph'] for x in cur))):
        carry=[]
        while len(cur)>1 and cur[-1]['w'].lower() in CLING: carry.insert(0,cur.pop())
        flush(); cur=carry
    cur.append(w)
    if w['w'][-1] in '.?!': flush()
    elif w['w'][-1] in ',;:' and len(cur)>=2: flush()
    elif i+1<len(words) and words[i+1]['s']-w['e']>0.45: flush()
flush()
C=[]
for k,c in enumerate(caps):
    s=c[0]['s']; e=c[-1]['e']
    nxt=caps[k+1][0]['s'] if k+1<len(caps) else None
    e = nxt if (nxt is not None and nxt-e<0.6) else e+0.25
    C.append({"s":s,"e":e,"words":[{"w":x['w'],"emph":x['emph']} for x in c]})
# --- keep intervals (source time)
keep=[]; start=max(0,words[0]['s']-0.12)
for a,b in zip(words,words[1:]):
    jump = b['i']!=a['i']+1
    if b['s']-a['e']>0.5 or jump:
        nxt=allw[a['i']+1]['s'] if a['i']+1<len(allw) else a['e']+1
        prv=allw[b['i']-1]['e'] if b['i']>0 else b['s']-1
        pa=min(0.15,max(0.0,nxt-a['e']-0.03)) if jump else 0.15
        pb=min(0.1,max(0.0,b['s']-prv-0.03)) if jump else 0.1
        keep.append([start,a['e']+pa]); start=b['s']-pb
keep.append([start,words[-1]['e']+1.0])
def m(t):
    o=0
    for a,b in keep:
        if t<a: return o
        if t<=b: return o+(t-a)
        o+=b-a
    return o
total=sum(b-a for a,b in keep)
for c in C: c['s']=round(m(c['s']),3); c['e']=round(m(c['e']),3)
# zooms: (source start, source end) -> section ends
Z=[(43.26,44.75),(96.52,98.3),(129.58,134.05)]
zooms=[[round(m(a),3),round(m(b),3)] for a,b in Z]
# section labels at section start
labels=[[round(m(45.16),3),"Jak na to jdu já"],[round(m(85.06),3),"Proč je výsledek jiný"]]
plan={"keep":keep,"total":total,"captions":C,"zooms":zooms,"labels":labels,"zoomSrc":Z}
json.dump(plan,open('plan.json','w'),ensure_ascii=False,indent=1)
print('cuts',len(keep)-1,'total',round(total,2))
for c in C: print(f"{c['s']:7.2f}-{c['e']:7.2f} "+' '.join(('*'+w['w']+'*') if w['emph'] else w['w'] for w in c['words']))
print(zooms, labels)
