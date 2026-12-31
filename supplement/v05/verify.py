"""冻结语料的外部坐标预期。无生产判格器依赖，预期表不从生成结果学习。"""
from inputs import D,read,digest,encode
from collections import Counter
import json
DB='966832acafe7cdface6b173299446b2fcd0a3273c5905aa51a471cd63f4d928e'
LINK='7e42b872416639c8029c1fceb5f57e8b6895077ea1e88e182cb630b998bd3725'
IDS=[8,10,11,*range(21,66)]
CONF={11,61,62,63,64,65}
RANDOM={22,23,24,35,36,39,44}
C={22,24,26,31,33,35,36,37,38,39,42,43,44,45,46,47,50,51,52,59}
# 按 R4 成员表和新增证据手列。每行依次为 P4、D2、T1、T2、T3 的 T 集合。
BASE=({24,35,36},{46},{22},{24,31,35,36,46},set())
ARM=(BASE[0],{46},set(),set(),set())
ENDO=(*BASE[:3],BASE[3]|{33},set())
EXPECTED={
 'record':BASE,'strict':BASE,'random':BASE,'arm':ARM,'arm22':ARM,
 'title':(set(),{46},{22},{24,31,35,36},set()),
 'endo':ENDO,'swap':ENDO,'alltime':(*BASE[:3],BASE[3]|{42},set()),
 'pure':BASE,'any':(*BASE[:4],{46}),'pure_arm':ARM,'any_arm':ARM}
FULL={'pure','any','pure_arm','any_arm'}
BOUND={'arm','arm22','pure_arm','any_arm'}
TRIPLES={'record':(10,6,5),'arm':(4,4,3),'arm22':(4,4,3),'title':(6,6,5),
 'strict':(16,12,10),'alltime':(11,7,6),'endo':(11,7,6),'swap':(11,7,6),
 'random':(10,6,5),'pure':(10,6,5),'any':(11,6,5),'pure_arm':(4,4,3),'any_arm':(4,4,3)}

def require(ok,label):
    if not ok: raise ValueError(label)
def same(a,b,label):
    require(encode(a)==encode(b),label)

def gold(mode):
    positive=dict(zip(['P4','D2','T1','T2','T3'],EXPECTED[mode]))
    positive['D5']=CONF if mode=='strict' else set()
    negative={'P4':{46,31} if mode in FULL else set() if mode=='title' else {31},
              'D6':set(IDS),'D5':set(IDS)-CONF}
    if mode=='random': negative.update(D2=RANDOM,D3=RANDOM)
    if mode=='arm22': negative.update(T1={22},T2={22},T3={22})
    ans={}
    for c in 'P4 D2 D3 D5 D6 T1 T2 T3'.split():
        for i in IDS:
            ans[f'S{i}/{c}']='T' if i in positive.get(c,()) else 'F' if i in negative.get(c,()) else 'U'
    return ans

def allowed(db,m):
    # 以冻结字段的纳入/排除清单限定来源。题名模式采用白名单。
    b=json.loads(encode(db))
    for k in list(b):
        field=k.split('/')[1]
        if m=='title' and not k.startswith('S0/') and field not in ('included','type','candidate'):
            b[k]['sources']=[s for s in b[k]['sources'] if s[0]==0]
        if m not in FULL and k.startswith('S46/') and field in ('tx','population'):
            b[k]['sources']=[s for s in b[k]['sources'] if s[0]<2]
        if not b[k]['sources'] or (field=='closed' and m!='arm22'): del b[k]
    return b

def check(db,links,m,out):
    require(digest(db)==DB and digest(links)==LINK,'冻结裁定、版本、来源、类型或映射变化')
    require(set(out)=={'active','grid'},'结果结构')
    a=allowed(db,m)
    same(out['active'],a,m+' 活动证据')
    truth=gold(m)
    g=out['grid']
    same({k:v['state'] for k,v in g.items()},truth,m+' 坐标真值')
    for key,state in truth.items():
        sid,c=key.split('/')
        i=int(sid[1:])
        v=g[key]
        prefix=sid+'/'
        paths=[prefix+'included','S0/'+c]
        fields=[]
        why='缺少可裁定依据'
        if c in ('D5','D6'):
            fields=['type']
            why='会议材料与例外未核'
        elif c=='P4' and prefix+'population' in a:
            fields=['population']
            why='题名不足以证明总体'
        elif c in ('D2','D3') and state!='U':
            fields=['random' if state=='F' else 'observational']
        elif c.startswith('T'):
            if m in BOUND:
                fields=['candidate']
                why='已指定但资料不足' if i in C else '候选未指定'
            if (i==22 and c=='T1') or (i in {24,31,33,35,36,42,46} and c=='T2' and prefix+'tx/primary' in a):
                fields.append('tx/primary')
                if i==33: why='药物归类待定'
                elif i==42: why='时窗外'
                elif m in BOUND:
                    fields.append('contrast')
                    why='有据异臂'
            if i==46 and c=='T3' and m in FULL:
                fields+=['tx/pembrolizumab','tx/sintilimab']
                why='有据异臂' if m=='any_arm' else '未证明独立单药臂'
            if i==22 and m=='arm22': fields.append('closed')
        paths.extend(prefix+x for x in sorted(fields))
        require(all(k in a for k in paths),key+' 缺前提')
        evidence=paths[2:] if state=='T' else []
        grade=None
        if state=='T':
            grade=0 if m=='title' else 2 if c in ('D5','T3') or (key=='S46/T2' and m in FULL) else 1
        same(v,dict(state=state,reason=why if state=='U' else '有据判定',
                    paths=paths,witnesses=evidence,grade=grade),m+' '+key+' 前提或状态说明')
    return Counter(truth.values())

if __name__=='__main__':
    db,links=read(D/'facts.json'),read(D/'links.json')
    for m in EXPECTED:
        print(m,check(db,links,m,read(D/(m+'.json'))))
    print('独立冻结坐标核对',len(EXPECTED)*384)
