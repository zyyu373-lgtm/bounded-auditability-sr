"""保留对照独立指定预期，冻结语料外的干预只比对所列分量。"""
from copy import deepcopy
from inputs import D,read,save,encode
from engine import run
from verify import gold,check,same,require
from collections import Counter
db,links=read(D/'facts.json'),read(D/'links.json')
log=[]
def note(section,name,expected,actual):
    same(expected,actual,name)
    log.append(dict(section=section,name=name,expected=expected,observed=actual))
def reject(name,op):
    try: op()
    except ValueError as e:
        log.append(dict(section='故障',name=name,expected='拒绝',observed='拒绝',reason=str(e)))
    else: raise AssertionError(name)

def experiment(section,name,m,changes,observations,modify):
    b=deepcopy(db)
    modify(b)
    out=run(b,links,m)
    expected=gold(m)
    expected.update(changes)
    same({k:v['state'] for k,v in out['grid'].items()},expected,name+' 全格')
    found={k:{f:out['grid'][k][f] for f in fields} for k,fields in observations.items()}
    note(section,name,observations,found)
    log[-1].update(mode=m,changes=changes,coordinates=384)
    return out

def withdraw(*ids):
    def op(b):
        for k in ids: b[k]['sources']=[]
    return op

P='S46/tx/pembrolizumab'
S='S46/tx/sintilimab'
A='S46/tx/primary'
for subset in [[P],[S],[P,S],[A],[A,P],[A,S],[A,P,S]]:
    change={}
    if A in subset: change['S46/T2']='U'
    if P in subset and S in subset: change['S46/T3']='U'
    left=[x for x in [P,S] if x not in subset]
    out=experiment('原资料撤证','撤去 '+' '.join(subset),'any',change,{
        'S46/T3':dict(witnesses=left,grade=2 if left else None),
        'S46/T2':dict(witnesses=[] if A in subset else [A]),
        'S46/P4':dict(state='F'),'S46/D2':dict(state='T')},withdraw(*subset))
    require(not set(subset)&set(out['active']),'撤证残留')
def remove_abstract(b):
    for k in ['S35/population','S35/tx/primary']:
        b[k]['sources']=[s for s in b[k]['sources'] if s[0]!=1]
experiment('原资料撤证','S35仅撤人群与治疗的摘要支持','record',{'S35/P4':'U'},
    {'S35/P4':dict(state='U',reason='题名不足以证明总体'),'S35/T2':dict(state='T',grade=0)},remove_abstract)
experiment('原资料撤证','S31撤混合反证','record',{'S31/P4':'U'},
    {'S31/P4':dict(state='U'),'S31/T2':dict(state='T')},withdraw('S31/population'))
experiment('原资料撤证','S22撤单纯化疗依据','arm22',{f'S22/T{i}':'U' for i in [1,2,3]},
    {'S22/T1':dict(state='U',reason='有据异臂')},withdraw('S22/closed'))
experiment('原资料撤证','S46撤表1','any',{'S46/P4':'U'},
    {'S46/P4':dict(state='U'),'S46/T3':dict(state='T')},withdraw('S46/population'))
experiment('原资料撤证','S31撤对照定位','arm',{},
    {'S31/T2':dict(reason='代号不同，未核对照')},withdraw('S31/contrast'))

def insert(k,v,depth=1):
    def op(b):
        b[k]=dict(value=v,sources=[[depth,'合成对照']],origin='test',version='0.5')
    return op
# 未写进冻结坐标表的用例。D3、同臂、NA、时间窗和纯单药对照。
for m,val in [('title','U'),('record','T')]:
    out=experiment('合成','仅摘要D3 '+m,m,{'S31/D3':val},{'S31/D3':dict(state=val)},
                   insert('S31/retrospective',True))
    require(('S31/retrospective' in out['active'])==(m=='record'),'题名泄漏')
for m,period,drug,unit,c,state in [
 ('arm','pre','RT','arm','T1','T'),('arm','pre','target','arm','T2','T'),
 ('arm','post','target','arm','T2','U'),('alltime','post','target','arm','T2','T'),
 ('pure_arm','pre','mono','patient','T3','U'),('pure_arm','pre','mono','arm','T3','T'),
 ('any_arm','pre','mono','patient','T3','T')]:
    k='S26/'+c
    experiment('合成',' '.join([m,period,drug,unit]),m,{k:state},{k:dict(state=state)},
               insert('S26/tx/test',['C',period,drug,unit]))
experiment('合成','明确不适用','record',{'S26/D3':'NA'},{'S26/D3':dict(state='NA')},
           insert('S26/na/D3',True))
experiment('合成','混合总体单突变臂','record',{}, {'S31/P4':dict(state='F')},
           insert('S31/arm/A/population','only'))
experiment('合成','无关事实','record',{}, {'S31/P4':dict(state='F')},insert('S31/note','无关'))
rev=deepcopy(dict(reversed(list(db.items()))))
for f in rev.values(): f['sources'].reverse()
base=run(db,links,'record')
note('不变性','事实和来源逆序',True,encode(run(rev,links,'record'))==encode(base))
b=deepcopy(db)
detached=run(b,links,'record')
b['S35/population']['sources'][0][1]='误改'
note('不变性','改输入不污染已生成结果',True,encode(detached)==encode(base))
reject('来源变更配旧轨迹',lambda:check(b,links,'record',detached))
reject('共享错误来源重算',lambda:check(b,links,'record',run(b,links,'record')))
for key,field,val in [('S31/population','version','0.4'),('S8/included','value',1),
                     ('S35/population','sources',[[True,'伪层级']]),('S35/population','sources',[[1,'']])]:
    b=deepcopy(db)
    b[key][field]=val
    reject(key+' '+field+' '+str(val),lambda:check(b,links,'record',run(b,links,'record')))
    if field=='version': reject('旧版本沿用原输出',lambda:check(b,links,'record',base))
for name in ['等计数错位','漏前提','跨报告','改变等级类型','缺反证','删除坐标','改NA','误改有效来源','错误臂','虚增阳性']:
    out=deepcopy(base)
    g=out['grid']
    if name=='等计数错位':
        g['S31/P4']['state']='U'
        g['S35/D3']['state']='F'
        require(Counter(x['state'] for x in g.values())==Counter(gold('record').values()),name)
    if name=='漏前提': g['S35/P4']['paths'].pop()
    if name=='跨报告': g['S35/P4']['paths'][-1]='S36/population'
    if name=='改变等级类型': g['S35/P4']['grade']=True
    if name=='缺反证': g['S31/P4']['paths'].pop()
    if name=='删除坐标': del g['S31/T2']
    if name=='改NA': g['S31/D3']['state']='NA'
    if name=='误改有效来源': out['active']['S35/population']['sources'].pop()
    if name=='错误臂': out['active'][A]['value'][0]='C'
    if name=='虚增阳性': g['S31/P4']['state']='T'
    reject(name,lambda:check(db,links,'record',out))
save('probes.json',log)
print('保留用例',len(log),Counter(x['section'] for x in log))
