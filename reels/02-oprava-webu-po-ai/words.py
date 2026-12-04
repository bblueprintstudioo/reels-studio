import json
d=json.load(open('transcript.json'))
FIX={
0:"Přišla za mnou klientka s tím, že jim někdo vytvořil kompletně web v AI.",
1:"A to by nebylo nic špatného, ale ten web jim vůbec nevyhovoval.",
4:"a to mu vyplivlo nějaký web a on ho odevzdal.",
6:"nebyly vhodně vybraný fotky.",
8:"protože ti návštěvníci toho webu nedokončili tu objednávku,",
9:"nedošli do toho finálního bodu, do kterého měli dojít.",
13:"ale jdu na to trošku jinak, chytře.",
17:"vymyslet pro ně vhodné umístění, rozložení a tak dále.",
19:"Takže já, než bych se prodrala tři tisíce fotek,",
23:"které mě absolutně nebavily",
24:"a většinou jsem se snažila to třeba na někoho delegovat.",
27:"kdo už s tím má zkušenost, s tou tvorbou webu,",
32:"a je to vlastně takový win-win pro všechny.",
39:"Mně to samozřejmě pomůže ten web udělat",
41:"a v podstatě mám takový superpowers.",
46:"teď jsou limity úplně nekonečný.",
47:"Takže win-win pro všechny a ano,",
48:"používejme AI pro tvorbu webu,",
49:"ale ne slepě, bez jakýchkoliv kroků navíc",
}
EMPH={0:"AI.",1:"nevyhovoval.",3:"AI",5:"srozumitelně",7:"hrozná,",10:"ničemu.",11:"parády.",13:"chytře.",14:"design",15:"autentický.",18:"tisíce",21:"AI,",23:"nebavily",25:"AI,",29:"výsledky,",30:"hra.",32:"win-win",34:"mění",38:"AI.",40:"kratší",41:"superpowers.",43:"cokoliv",46:"nekonečný.",49:"slepě,",50:"potřeba."}
words=[]
for i,s in enumerate(d):
    ow=[(w['w'].strip(),w['s'],w['e']) for w in s['words'] if w['w'].strip()]
    txt=FIX.get(i)
    if txt is None: nw=[[w,a,b] for w,a,b in ow]
    else:
        toks=txt.split()
        if len(toks)==len(ow): nw=[[t,a,b] for t,(w,a,b) in zip(toks,ow)]
        else:
            # map by char position across original word times
            L=sum(len(t)+1 for t in toks); s0=ow[0][1]; e0=ow[-1][2]
            # piecewise: cumulative char fraction of original words -> times
            oc=[0]; 
            for w,a,b in ow: oc.append(oc[-1]+len(w)+1)
            def tt(f):
                x=f*oc[-1]
                for k,(w,a,b) in enumerate(ow):
                    if x<=oc[k+1]: return a+(b-a)*(x-oc[k])/(oc[k+1]-oc[k])
                return e0
            nw=[];c=0
            for t in toks:
                nw.append([t,tt(c/L),tt((c+len(t))/L)]); c+=len(t)+1
    em=EMPH.get(i)
    for t,a,b in nw: words.append({"w":t,"s":a,"e":b,"seg":i,"emph":t==em})
    if em: assert any(w['emph'] for w in words if w['seg']==i), (i,em)
json.dump(words,open('words.json','w'),ensure_ascii=False,indent=0)
print(len(words))
