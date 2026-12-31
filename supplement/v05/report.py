"""从网格生成所有主案例统计和文稿片段。"""
from inputs import D,OLD,read,save,MODES
from collections import Counter,defaultdict
from random import Random
from statistics import mean

links=read(D/'links.json')
results={m:read(D/(m+'.json'))['grid'] for m in MODES}
g={m:{k:x['state'] for k,x in r.items()} for m,r in results.items()}
# 旧三值表仅供历史对照
historical=next((OLD.parent/'审计报告').glob('三值审计-未知*')).read_text(encoding='utf8')
rows=[list(map(str.strip,s.strip('|').split('|'))) for s in historical.splitlines() if s.startswith('|')]
rows=[r for r in rows if r[0] in 'P4 D2 D3 T1 T2 T3 D5 D6'.split()]
assert len(rows)==16
for j,m in enumerate(['old','oldarm']):
    g[m]={}
    for c,t,f,u,yes,no in rows[8*j:8*j+8]:
        for i in links:
            g[m]['S'+i+'/'+c]='T' if i in yes.split(', ') else 'F' if i in no.split(', ') else 'U'
        assert [sum(g[m]['S'+i+'/'+c]==x for i in links) for x in 'TFU']==list(map(int,[t,f,u]))

def summarize(a):
    atoms=sorted(k for k,v in a.items() if v=='T')
    reports=sorted({x.split('/')[0] for x in atoms})
    keys=sorted({links[s[1:]]['trial'] for s in reports})
    z=Counter(a.values())
    return dict(atoms=atoms,reports=reports,keys=keys,triple=list(map(len,[atoms,reports,keys])),
                counts=[z[x] for x in ['T','F','U','NA']])
s={m:summarize(a) for m,a in g.items()}
save('summary.json',s)

pairs={}
for a,b in [('old','swap'),('old','record'),('old','oldarm'),('alltime','endo'),
            ('title','record'),('record','pure'),('pure','any'),('record','arm'),
            ('pure','pure_arm'),('any','any_arm'),('arm','arm22')]:
    diff={}
    for kind in ['atoms','reports','keys']:
        left,right=set(s[a][kind]),set(s[b][kind])
        diff[kind]=dict(lost=sorted(left-right),added=sorted(right-left))
    diff['transition']=dict(Counter(g[a][k]+'→'+v for k,v in g[b].items()))
    pairs[a+'-'+b]=diff
save('changes.json',pairs)

def sensitivity(a,b,merge):
    groups=defaultdict(list)
    for i in sorted(map(int,links)):
        t=links[str(i)]['trial']
        groups[8 if merge and t==46 else t].append('S'+str(i))
    units=[]
    for ids in groups.values():
        delta=sum((g[b][k]=='U')-(v=='U') for k,v in g[a].items() if k.split('/')[0] in ids)
        units.append((8*len(ids),delta))
    rng=Random(20261229)
    values=[]
    for _ in range(20000):
        n,u=map(sum,zip(*rng.choices(units,k=len(units))))
        values.append(100*u/n)
    values.sort()
    return dict(clusters=len(units),pp=100*sum(y for x,y in units)/384,
        equal=100*mean(y/x for x,y in units),low=values[499],high=values[19499])
boot={m:[sensitivity(m,b,j) for j in [False,True]] for m,b in [
      ('record','arm'),('pure','pure_arm'),('any','any_arm')]}
save('clusters.json',boot)
def md(head,body):
    return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [head,['---']*len(head),*body])
table=md(['设定','警报格','报告','试验键','F','U','NA','U/适用格'],
         [[m,*v['triple'],*v['counts'][1:],f"{v['counts'][2]}/{384-v['counts'][3]}"] for m,v in s.items()])
arms=[]
for k in pairs['record-arm']['atoms']['lost']:
    sid=k.split('/')[0]
    loc=read(D/'facts.json')[sid+'/contrast']
    arms.append([k,*loc['value'],loc['sources'][0][1],results['arm'][k]['reason']])
contrast=md(['警报格','术前触发方案','化疗候选 C','原始报告依据','切换后 U 的原因'],arms)
why={}
for m in ['arm','arm22','pure_arm','any_arm']:
    z=Counter()
    for k,v in results[m].items():
        if '/T' not in k: continue
        z[v['reason']]+=1
    why[m]=dict(z)
save('reasons.json',why)
census=md(['记录→候选臂','簇数','按格差值','按簇等权差值','重抽中间 95%'],
 [[m,x['clusters'],f"{x['pp']:.4f}",f"{x['equal']:.3f}",f"{x['low']:.3f} 至 {x['high']:.3f}"] for m,z in boot.items() for x in z])
t,n,q=s['record']['triple']
abstract=(f'摘要层基线产生 {t} 个警报格，涉及 {n} 份报告、{q} 个试验键。候选臂模式保留 {len(s["arm"]["atoms"])} 格，'
          f'{sum(v=="U" and "/T" in k for k,v in g["arm"].items())} 个治疗格均未定。补入 S46 全文后，要求独立单药臂时有 {len(s["pure"]["atoms"])} 格警报，'
          f'允许任一患者实际使用时有 {len(s["any"]["atoms"])} 格，两者均涉及 {s["any"]["triple"][1]} 份报告、{s["any"]["triple"][2]} 个试验键。')
assert s['pure']['reports']==s['any']['reports'] and s['pure']['keys']==s['any']['keys']
parts=dict(abstract=abstract,table=table,contrast=contrast,clusters=census)
save('parts.json',parts)
(D/'results.md').write_text('# v0.5 逐格复算\n\n'+'\n\n'.join(parts.values())+'\n',encoding='utf8')
print(abstract,why)
