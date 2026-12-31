from copy import deepcopy
from source import facts, dump
from replay import run,exception
from verify import verify
if not __debug__: raise RuntimeError
base=run(facts)['alerts']
results={}
def test(name,db,remove=(),plus=(),mode='record'):
    out=run(db,mode)['alerts']
    verify(db,mode,out)
    expected=(set(base)-set(remove))|set(plus)
    assert expected==set(out),name
    results[name]=[sorted(expected),sorted(out)]
    return out
for field in ['population','included','tx','rule']:
    db=deepcopy(facts)
    k='S35/'+field if field!='rule' else 'S0/P4'
    db[k]['sources']=[]
    test('撤证'+field,db,dict(population=['S35/P4'],included=['S35/P4','S35/T2'],
         tx=['S35/T2'],rule=['S24/P4','S35/P4','S36/P4'])[field])
db=deepcopy(facts)
db['S35/population']['sources']=[s for s in db['S35/population']['sources'] if s[0]==0]
test('仅余题名不足以证全称',db,['S35/P4'])
db=deepcopy(facts)
db['S35/tx']['sources']=[s for s in db['S35/tx']['sources'] if s[0]==0]
assert test('支持降级',db)['S35/T2']['grade']==0
db=deepcopy(facts)
db['S35/population']['value']='mixed'
for a,v in [('a','only'),('b','wild')]:
    db['S35/arm/'+a]=dict(value=v,trial=35)
test('混合总体与单突变臂',db,['S35/P4'])
for d in ['RT','CRT']:
    db=deepcopy(facts)
    db['S22/tx']['value']=['A','pre',d]
    test(d,db)
db=deepcopy(facts)
db['S22/tx']['value'][1]='post'
test('术后放疗',db,['S22/T1'])
db=deepcopy(facts)
db['S31/candidate']['value']='A'
removed=[k for k in base if '/T' in k]
test('臂切换',db,removed,['S31/T2'],'arm')
test('不跨臂',facts,removed,mode='arm')
db=deepcopy(dict(reversed(list(facts.items()))))
for f in db.values(): f['sources'].reverse()
assert test('逆序',db)==base
db['S31/noise']={'value':1}
assert test('无关输入',db)==base
for role,v in [('other','保留'),('comparator','条件豁免'),('?','保留待核')]:
    for id in ['S35','X900']:
        assert exception([id+'/P4'],{id:role})[id+'/P4']==v
        results[id+role]=[v,v]
for field in ['value','version','source','grade','missing','scope']:
    v=deepcopy(base)
    a=v['S35/P4']
    if field=='value': a['trace'][2][1]='mixed'
    if field=='version': a['trace'][2][2]='0.3'
    if field=='source': a['trace'][2][3].pop()
    if field=='grade': a['grade']=0
    if field=='missing': del v['S31/T2']
    if field=='scope': a['rule']='arm/P4'
    try: verify(facts,'record',v)
    except ValueError: results[field]=['拒绝','拒绝']
    else: raise AssertionError(field)
dump('tests.json',results)
print(len(results),'项通过')
