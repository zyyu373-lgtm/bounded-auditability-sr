"""按手册直接判格。无闭世界否定。"""
import json
from source import rows, HERE, dump, links
CR = 'P4 D2 D3 T1 T2 T3 D5 D6'.split()
MODES = ['record','arm','title','strict','alltime','endo','swap','random']
def run(db, mode='record'):
    assert mode in MODES
    grid, alerts = {}, {}
    for i in rows:
        prefix=f'S{i}/'
        local={k[len(prefix):]:v for k,v in db.items() if k.startswith(prefix)}
        def get(field):
            f=local.get(field)
            if not f or not f['sources']: return None
            depth=max(a for a,b in f['sources'])
            if field=='population' and depth<1: return None
            if mode=='title' and field in ('tx','observational','population'):
                if field=='population' or not any(a==0 for a,b in f['sources']): return None
            return f['value']
        for c in CR:
            key=prefix+c
            why='题名未提供充分依据' if mode=='title' else (
                '指定摘要未形成裁定' if 'tx' in local else '未逐篇核摘要')
            value='U'
            fields=[]
            if c=='P4':
                fields=['population']
                if get('population')=='only': value='T'
                if get('population')=='mixed': value='F'
            elif c in ('D2','D3'):
                fields=['observational' if c=='D2' else 'retrospective']
                if get(fields[0]): value='T'
                elif mode=='random' and get('random'): value='F'; fields=['random']
            elif c in ('D5','D6'):
                fields=['type']
                if get('type')=='论文' or (get('type')=='会议' and c=='D6'): value='F'
                elif get('type')=='会议':
                    why='未核原会议材料与例外'
                    if mode=='strict': value='T'
            else:
                fields=['tx']
                tx=get('tx')
                if mode=='arm':
                    fields.append('candidate')
                    why='候选臂资料不足，禁止跨臂继承'
                if tx:
                    arm,time,drug=tx
                    rule={'RT':'T1','CRT':'T1','target':'T2','mono':'T3'}.get(drug)
                    if drug=='endo' and mode in ('endo','swap'): rule='T2'
                    if drug=='endo' and c=='T2': why='药物类别待裁'
                    if time=='post' and c==rule: why='术后触发不适用，术前未作穷尽否定'
                    if (mode!='arm' or arm==get('candidate')!='?') and (
                       time=='pre' or (time=='post' and mode=='alltime')) and rule==c:
                        value='T'
            req=[prefix+'included','S0/'+c]+[prefix+f for f in fields]
            if not get('included') or not db.get('S0/'+c,{}).get('sources') or not db['S0/'+c]['value']:
                value,why='U','纳入或规则撤证'
            grid[key]=[value,why if value=='U' else '依据见事实键',req,
                       '题名及清单' if mode=='title' or 'tx' not in local else '清单及重点摘要']
            if value=='T':
                trace=[]
                for k in req:
                    f=db[k]
                    src=sorted(s for s in f['sources'] if mode!='title' or
                               k.split('/')[1] not in ('tx','observational') or s[0]==0)
                    trace.append([k,f['value'],f['version'],src])
                alerts[key]=dict(trace=trace,grade=min(t[3][-1][0] for t in trace),
                     rule=mode+'/'+c,link=i,conclusion=key)
    return dict(grid=grid,alerts=alerts)

def exception(alerts,roles):
    return {k:('保留' if not k.endswith('/P4') else
              {'comparator':'条件豁免','other':'保留'}.get(roles.get(k.split('/')[0]),'保留待核'))
            for k in alerts}

if __name__=='__main__':
    db=json.loads((HERE/'facts.json').read_text(encoding='utf8'))
    result={m:run(db,m) for m in MODES}
    for mode,v in result.items():
        print(mode,len(v['alerts']),sorted(v['alerts']))
    dump('traces.json',{m:v['alerts'] for m,v in result.items()})
    dump('grids.json',{m:v['grid'] for m,v in result.items()})
    dump('exceptions.json',{r:exception(result['record']['alerts'],{f'S{i}':r for i in rows})
                            for r in ['comparator','other','unknown']})
