"""判格器固定后另编的组合对照。仅由本轮同一作者执行，不是外部盲验。"""
from inputs import D,read,save
from hashlib import sha256
from engine import run
from verify import same,gold

def fixture():
    return read(D/'facts.json')
fingerprint=sha256((D/'engine.py').read_text(encoding='utf8').encode()).hexdigest()
same(fingerprint,'b82dd4a16b9469b7a67c58fa77085aa3c5c9cae073c092d00d5d8e4170082e1b','判格器版本')
links=read(D/'links.json')
tests=[]
def expect(name,db,m,delta,key,witnesses,grade):
    exp=gold(m)
    exp.update(delta)
    grid=run(db,links,m)['grid']
    same({k:v['state'] for k,v in grid.items()},exp,name)
    actual=[grid[key][k] for k in ('state','witnesses','grade')]
    expected=[exp[key],witnesses,grade]
    same(actual,expected,name)
    tests.append(dict(name=name,mode=m,cell=key,expected=expected,actual=actual,changes=delta))
# 既有证据的组合撤回，留一单药、同时撤表1与靶向。
db=fixture()
for k in ['S46/population','S46/tx/primary','S46/tx/sintilimab']:
    db[k]['sources']=[]
expect('S46 三项组合撤证',db,'any',{'S46/P4':'U','S46/T2':'U'},
       'S46/T3',['S46/tx/pembrolizumab'],2)
# 合成：同一报告同一条件有跨时、跨臂、不同来源层级的支持。
db=fixture()
for suffix,group,period,depth in [('a','C','post',1),('b','A','pre',1),('c','C','pre',0)]:
    db['S26/tx/'+suffix]=dict(version='0.5',origin='test',value=[group,period,'RT','arm'],
                               sources=[[depth,'合成 '+suffix]])
for m,ids,grade in [('record','bc',1),('title','c',0),('alltime','abc',1),('arm','c',0)]:
    expect('跨时跨臂 '+m,db,m,{'S26/T1':'T'},'S26/T1',['S26/tx/'+k for k in ids],grade)
db['S26/tx/c']['sources']=[]
expect('撤同臂术前支持后无继承',db,'arm',{},'S26/T1',[],None)
save('holdout.json',dict(engine=fingerprint,cases=tests))
print('判格器固定后的组合对照',len(tests),'项通过')
