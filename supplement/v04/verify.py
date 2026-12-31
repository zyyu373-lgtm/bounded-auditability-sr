"""独立枚举有效证明，不调用生产判格器。以 source.py 为信任边界。"""
from source import facts, rows, links, HERE
import json
def read(name):
    return json.loads((HERE/(name+'.json')).read_text(encoding='utf8'))

def verify(db, mode, proofs):
    expected={}
    for i in rows:
        p=f'S{i}/'
        def val(name):
            f=db.get(p+name)
            if not f or not f['sources']: return
            if mode=='title' and name in ['tx','observational'] and min(f['sources'])[0]!=0: return
            return f['value']
        def prove(c,*args):
            rule='S0/'+c
            if not val('included') or rule not in db or not db[rule]['sources'] or not db[rule]['value']: return
            paths=[p+'included',rule]+[p+x for x in args]
            steps=[]
            grades=[]
            for path in paths:
                f=db[path]
                evidence=sorted(f['sources'])
                if mode=='title' and path in (p+'tx',p+'observational'):
                    evidence=[s for s in evidence if s[0]==0]
                grades.append(max(x[0] for x in evidence))
                steps.append([path,f['value'],'0.4',evidence])
            expected[p+c]={'trace':steps,'grade':min(grades),'link':i,'rule':mode+'/'+c,'conclusion':p+c}
        if mode!='title' and val('population')=='only' and max(db[p+'population']['sources'])[0]>=1:
            prove('P4','population')
        if val('observational'): prove('D2','observational')
        if val('retrospective'): prove('D3','retrospective')
        if mode=='strict' and val('type')=='会议': prove('D5','type')
        if not val('tx'): continue
        a,t,d=val('tx')
        if t not in (['pre','post'] if mode=='alltime' else ['pre']): continue
        if mode=='arm' and (a=='?' or val('candidate')!=a): continue
        for c,drugs in [('T1',['CRT','RT']),('T2',['target']+(['endo'] if mode in ['endo','swap'] else [])),('T3',['mono'])]:
            if d in drugs: prove(c,*(['tx','candidate'] if mode=='arm' else ['tx']))
    if expected!=proofs: raise ValueError('前提、来源、版本、等级、作用域或成员不符')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('禁止优化模式')
    assert read('facts')==facts and read('links')=={str(i):v for i,v in links.items()}
    traces,grids=read('traces'),read('grids')
    assert set(traces)==set(grids)==set('record arm title strict alltime endo swap random'.split())
    for m,v in traces.items():
        verify(facts,m,v)
        assert set(grids[m])=={f'S{i}/{c}' for i in rows for c in 'P4 T1 T2 T3 D2 D3 D5 D6'.split()}
        assert set(v)=={k for k,g in grids[m].items() if g[0]=='T'}
    print('独立核验通过',sum(map(len,traces.values())),'条情景证明')
