from collections import Counter,defaultdict
from random import Random
from source import DATA,HERE,rows,links,dump
from verify import read
import json
def md(pattern):
    f=next((DATA.parent/'审计报告').glob(pattern))
    return [list(map(str.strip,x.strip('|').split('|'))) for x in f.read_text(encoding='utf8').splitlines() if x.startswith('|')]
def data(name):
    return json.loads((DATA/name).read_text(encoding='utf-8-sig'))
g={m:{tuple(k.split('/')):v[0] for k,v in a.items()} for m,a in read('grids').items()}
sr=[r for r in md('三值审计-未知*') if r[0] in 'P4 D2 D3 T1 T2 T3 D5 D6'.split()]
assert len(sr)==16
for j,m in enumerate(['old','oldarm']):
    g[m]={}
    for c,t,f,u,ts,fs in sr[j*8:j*8+8]:
        for i in rows:
            g[m]['S'+str(i),c]='T' if str(i) in ts.split(', ') else 'F' if str(i) in fs.split(', ') else 'U'
    raw=data('formal_model_results.json')['modes'][['study_trial_level','arm_trial_level'][j]]
    assert {('S'+v['study'],v['criterion']) for v in raw['conflicts']}=={k for k,v in g[m].items() if v=='T'}
ren=md('三值审计-机器人*')
unknown={(v[0],v[1]):v[3] for v in ren if len(v)==4 and v[2]=='U'}
other={'Ren':[]}
for v in ren:
    if len(v)!=5 or not v[2].isdigit(): continue
    for w in ren:
        if len(w)!=6 or not w[3].isdigit(): continue
        note=unknown.get((v[0],w[0]))
        assert w[4]=='0'
        other['Ren'].append(dict(unit=v[0],criterion=w[0],status='U' if note else 'T',ev=w[2],note=note or '由零F和逐格U名单重构'))
for k,v in data('audits_batch3.json').items():
    other[dict(tyg_pad='Fu',bfr_umbrella='Chen',floating_hip_ipd='Lixa')[k]]=v['audit']['cells']
for m,a in other.items():
    g[m]={(x['unit'],x['criterion']):x['status'] for x in a}
    assert len(g[m])==len(a)==len({k[0] for k in g[m]})*len({k[1] for k in g[m]})
    for x in a:
        x['depth']='历史编码 '+x['ev']
        if x['status']=='U':
            x['reason']='指定范围未见' if '未报告' in x['note'] or '未逐' in x['note'] else '见历史说明，未追认核查深度'
dump('other.json',other)
def counts(a):
    z=Counter(a.values())
    assert set(z)<=set(['T','F','U','NA'])
    n=len(a)-z['NA']
    return f"{z['T']} | {z['F']} | {z['U']} | {z['NA']} | {z['U']}/{n} ({100*z['U']/n:.2f}%)"
def table(items):
    return '\n'.join(['| 网格 | T | F | U | NA | U/适用格 |','|---|---:|---:|---:|---:|---:|']+
        [f'| {m} | {counts(a)} |' for m,a in items])
lines=[table(g.items()),'\n### 逐列分布\n',table((m+'/'+c,{k:v for k,v in g[m].items() if k[1]==c})
    for m in ['record','arm'] for c in sorted({k[1] for k in g[m]}))]
summary={}
for m,a in g.items():
    summary[m]={c:counts({k:v for k,v in a.items() if k[1]!=c}) for c in sorted({k[1] for k in a})}
dump('drop.json',summary)
def members(m): return {'/'.join(k) for k,v in g[m].items() if v=='T'}
delta={}
for m in ['record','arm','swap','strict','title','random','endo','alltime','oldarm']:
    b='old' if m in ['record','swap','oldarm'] else 'record'
    delta[m]=dict(base=b,lost=sorted(members(b)-members(m)),added=sorted(members(m)-members(b)),
        paired=dict(Counter(g[b][k]+'→'+v for k,v in g[m].items())))
dump('delta.json',delta)
dump('atoms.json',{k:dict(link=links[int(k.split('/')[0][1:])],status={m:k in members(m) for m in delta},
    evidence=[x for x in read('facts') if x.startswith(k.split('/')[0]+'/')])
    for k in sorted(members('old')|members('record'))})
clusters=defaultdict(list)
for i in sorted(rows): clusters[links[i]['trial']].append('S'+str(i))
assert len(clusters)==43
def bootstrap(m,n):
    rng=Random(20261229)
    units=[(8*len(ids),*[sum(v=='U' for (u,c),v in g[x].items() if u in ids) for x in [m,n]]) for ids in clusters.values()]
    changes=[]
    for _ in range(20000):
        total,x,y=map(sum,zip(*rng.choices(units,k=43)))
        changes.append(100*(y-x)/total)
    changes.sort()
    return [round(changes[i],3) for i in [499,19499]]
sens={b:bootstrap(a,b) for a,b in [('old','oldarm'),('record','arm'),('title','record')]}
sens['假定Fu唯一F不适用']=counts({k:'NA' if v=='F' else v for k,v in g['Fu'].items()})
dump('sensitivity.json',sens)
(HERE/'tables.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
print(lines[0],sens,delta['arm'],delta['oldarm'])
