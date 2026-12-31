"""在隔离的来源副本上判格。每个治疗方案有独立标识。"""
from inputs import D,read,save,CR,MODES,encode
import json

def active(db,mode):
    if mode not in MODES: raise ValueError(mode)
    full=mode in ('pure','pure_arm','any','any_arm')
    visible={}
    for k,f in json.loads(encode(db)).items():
        if f['version']!='0.5': raise ValueError('非活动版本 '+k)
        sid,field,*rest=k.split('/')
        v=f['value']
        if sid=='S0' or field in ('random','observational','included','retrospective','na'):
            if type(v)!=bool: raise ValueError('必须为布尔值 '+k)
        if field=='tx' and (len(rest)!=1 or type(v)!=list or len(v)!=4 or
                not all(type(x)==str and x.strip() for x in v) or v[1] not in ('pre','post')
                or v[2] not in ('RT','CRT','mono','target','endo') or v[3] not in ('patient','arm')):
            raise ValueError(k)
        if field=='type' and v not in ('会议','论文'): raise ValueError(k)
        if field=='population' and v not in ('mixed','only'): raise ValueError(k)
        if field=='candidate' and (type(v)!=str or not v): raise ValueError(k)
        if field.startswith('tx') and field!='tx': raise ValueError(k)
        if field=='closed' and mode!='arm22': continue
        supports=[]
        for e,loc in f['sources']:
            if type(e)!=int or e not in (0,1,2) or not isinstance(loc,str) or not loc.strip():
                raise ValueError(k)
            if sid!='S0' and field not in ('included','candidate','type'):
                if mode=='title' and e>0: continue
                if e==2 and not full: continue
            supports.append([e,loc])
        if supports:
            f['sources']=sorted(supports)
            visible[k]=f
    return visible

def run(db,links,mode):
    a=active(db,mode)
    arm=mode in ('arm','arm22','pure_arm','any_arm')
    grid={}
    for i in links:
        sid='S'+i
        local={k.split('/',1)[1]:v for k,v in a.items() if k.startswith(sid+'/')}
        def val(key):
            return local[key]['value'] if key in local else None
        for c in CR:
            key=sid+'/'+c
            common=[sid+'/included','S0/'+c]
            reason='缺少可裁定依据'
            status='U'
            supporting=[]
            used=[]
            if any(k not in a or a[k]['value'] is not True for k in common):
                reason='框架前提未生效'
            elif val('na/'+c) is True:
                status='NA'
                used=['na/'+c]
            elif c=='P4':
                if 'population' in local:
                    used=['population']
                    if max(local['population']['sources'])[0]>=1:
                        status={'only':'T','mixed':'F'}[val('population')]
                    else: reason='题名不足以证明总体'
            elif c.startswith('T'):
                candidate=val('candidate')
                if arm:
                    if candidate: used.append('candidate')
                    reason='候选未指定' if candidate in (None,'?') else '已指定但资料不足'
                for name in sorted(local):
                    if not name.startswith('tx/'): continue
                    group,period,drug,unit=val(name)
                    category={'RT':'T1','CRT':'T1','target':'T2','mono':'T3','endo':'T2'}[drug]
                    if c!=category: continue
                    used.append(name)
                    if arm and candidate in (None,'?'): continue
                    if period!='pre' and not (period=='post' and mode=='alltime'):
                        reason='时窗外'
                        continue
                    if drug=='endo' and mode not in ('endo','swap'):
                        reason='药物归类待定'
                        continue
                    if c=='T3' and unit!='arm' and mode not in ('any','any_arm'):
                        reason='未证明独立单药臂'
                        continue
                    if arm and group!=candidate:
                        if 'contrast' in local and group=='A' and candidate=='C':
                            used.append('contrast')
                            reason='有据异臂'
                        elif group=='B' and candidate=='C':
                            reason='有据异臂'
                        else: reason='代号不同，未核对照'
                        continue
                    supporting.append(name)
                if supporting: status='T'
                elif arm and candidate not in (None,'?') and val('closed')==[candidate,'pre']:
                    used.append('closed')
                    status='F'
            elif c in ('D2','D3'):
                field='observational' if c=='D2' else 'retrospective'
                if val(field) is True: status='T'; used=[field]
                elif mode=='random' and val('random') is True: status='F'; used=['random']
            elif val('type'):
                used=['type']
                if c=='D6' or val('type')=='论文': status='F'
                elif mode=='strict': status='T'
                else: reason='会议材料与例外未核'
            if status=='T' and not supporting:
                supporting=used.copy()
            paths=[k for k in common if k in a]+[sid+'/'+x for x in sorted(set(used))]
            witnesses=[sid+'/'+x for x in supporting]
            grade=None
            if status=='T':
                depth=lambda k:max(a[k]['sources'])[0]
                required=common.copy()
                if arm and c.startswith('T'):
                    required.append(sid+'/candidate')
                grade=min(*(depth(k) for k in required),max(map(depth,witnesses)))
            grid[key]=dict(state=status,reason=reason if status=='U' else '有据判定',
                           paths=paths,witnesses=witnesses,grade=grade)
    return dict(active=a,grid=grid)

if __name__=='__main__':
    db,links=read(D/'facts.json'),read(D/'links.json')
    for m in MODES:
        save(m+'.json',run(db,links,m))
