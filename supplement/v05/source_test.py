"""按来源撤证，另与只改两项事实的对照比较。历史定位不参与判格。"""
from copy import deepcopy
from inputs import D,read,save
from verify import same,gold
from engine import run

db=read(D/'facts.json')
links=read(D/'links.json')
def withdraw_pmid(facts,pmid):
    target=['PMID',str(pmid)]
    removed=[]
    for key,item in facts.items():
        kept=[]
        for layer,loc in item['sources']:
            if loc.split()[:2]==target:
                removed.append([key,layer,loc])
            else: kept.append([layer,loc])
        item['sources']=kept
    return sorted(removed)

after=deepcopy(db)
removed=withdraw_pmid(after,31194613)
same([k for k,e,l in removed],['S35/contrast','S35/population','S35/tx/primary'],'完整来源清单')
same(withdraw_pmid(deepcopy(after),31194613),[],'全库残留')
results={'removed':removed}
for mode in ('record','arm'):
    for whole in (False,True):
        test=deepcopy(after)
        if not whole: test['S35/contrast']=db['S35/contrast']
        out=run(test,links,mode)
        residue=sorted(k for k,v in out['active'].items() if any(
            '31194613' in loc or (k.startswith('S35/') and e==1) for e,loc in v['sources']))
        same(residue,[] if whole else ['S35/contrast'],'生效层残留')
        g=out['grid']
        expected=gold(mode)
        expected['S35/P4']='U'
        same({k:v['state'] for k,v in g.items()},expected,'撤证全格')
        t=g['S35/T2']
        if mode=='record':
            same([t['state'],t['grade'],t['witnesses']],['T',0,['S35/tx/primary']],'题名保留')
        else:
            same([t['state'],t['reason'],'S35/contrast' in t['paths']],
                 ['U','代号不同，未核对照' if whole else '有据异臂',not whole],'异臂依据')
        results[mode+('_whole' if whole else '_partial')]=dict(residue=residue,P4=g['S35/P4'],T2=t)

# 仅改变候选定位支持；同臂治疗 E2，规则与纳入均为 E2。
grades=[]
for sources,expected in [([],None),([0],0),([1],1),([2],2),([0,2],2)]:
    b=deepcopy(db)
    b['S46/candidate']['sources']=[[e,'合成定位'] for e in sources]
    b['S46/tx/primary']['value'][0]='C'
    y=run(b,links,'any_arm')
    cell=y['grid']['S46/T2']
    same([cell['state'],cell['grade']],['T' if sources else 'U',expected],'候选必要前提')
    if sources: same('S46/candidate' in cell['paths'],True,'候选路径')
    grades.append(dict(sources=sources,expected=expected,cell=cell))
results['synthetic']=grades
save('source_test.json',results)
print('S35 部分与完整撤证 × 两模式通过，整撤无残留；候选层级五组通过')
