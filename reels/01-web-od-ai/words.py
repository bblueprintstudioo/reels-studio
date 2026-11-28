import json
d=json.load(open('transcript_l3.json'))
W=[]  # [text, s, e]
for i,s in enumerate(d):
    for w in s['words']: W.append([w['w'].strip(), w['s'], w['e'], i])
def find(seg, txt):
    for k,w in enumerate(W):
        if w[3]==seg and w[0]==txt: return k
    raise Exception((seg,txt))
def rep(seg, txt, new):
    k=find(seg,txt); W[k][0]=new
def split(seg, txt, a, b):
    k=find(seg,txt); t,s,e,sg=W[k]; m=s+(e-s)*len(a)/(len(a)+len(b))
    W[k:k+1]=[[a,s,m,sg],[b,m,e,sg]]
def merge(seg, t1, t2, new):
    k=find(seg,t1); assert W[k+1][0]==t2; W[k:k+2]=[[new,W[k][1],W[k+1][2],seg]]
rep(3,'pavločka,','pomlčka,'); rep(3,'nepůsobil','působil')
rep(5,'se','si'); rep(5,'povodcí','pomocí')
split(7,'Designí','Design','mi'); rep(7,'iniciator,','iniciátor,')
split(10,'Či','Jen','si'); rep(10,'představěj,','představte,'); merge(10,'procházím','se.','procházím')
rep(11,'Těma','těma'); rep(11,'fotkama','fotkama.'); rep(11,'mě','Mě'); rep(11,'polelo','polilo'); split(11,'kterou','se','kterou')
split(15,'Nekaždý','Ne','každý'); merge(15,'100','%','stoprocentně')
merge(18,'vin','-vin','win-win'); rep(20,'prodívat','prodírat'); rep(24,'jaké','jaký')
# emphasis: (segment, word)
EMPH=[(0,'AI,'),(2,'výsledky,'),(2,'smysl,'),(3,'strojově,'),(4,'autenticita.'),(5,'parády.'),(6,'chytře.'),(7,'orchestrátor,'),
      (8,'autenticky,'),(9,'tisíce'),(11,'horko.'),(12,'instrukcí'),(14,'moderuju,'),(14,'plyne?'),(15,'stoprocentně'),(15,'hloupé'),(16,'ruku'),(16,'nezbytný'),
      (17,'dál.'),(17,'třetinu.'),(18,'win-win'),(19,'člověkem'),(20,'skeptiční'),(22,'pomocník,'),(22,'zaměstnanec,'),(22,'ruka'),(23,'hodinovku.'),(24,'ukážu,')]
words=[{"w":w[0],"s":w[1],"e":w[2],"seg":w[3],"emph":False} for w in W]
for seg,t in EMPH:
    k=[i for i,w in enumerate(words) if w['seg']==seg and w['w']==t][0]; words[k]['emph']=True
json.dump(words,open('words.json','w'),ensure_ascii=False,indent=0)
print(' '.join(('*'+w['w']+'*') if w['emph'] else w['w'] for w in words))
