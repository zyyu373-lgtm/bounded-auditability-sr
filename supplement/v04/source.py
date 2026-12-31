"""手工裁定与机器可读支持关系。S 编号均指 Sorin 2024 的引文号。"""
from pathlib import Path
import csv, json, re
HERE = Path(__file__).resolve().parent
DATA = HERE.parent / '数据'
rows = {int(x['ref']): x for x in csv.DictReader(
    (DATA/'sorin2024_included_consistency.csv').open(encoding='utf-8-sig'))}
assert len(rows) == 48
parent = {11:10, 28:27, 36:35, 64:8, 65:8}
names = {8:'CheckMate 816',10:'KEYNOTE-671',21:'NADIM II',23:'TD-FOREKNOW',
         27:'NADIM',35:'EMERGING-CTONG 1103',41:'AEGEAN',61:'CheckMate 77T',
         62:'RATIONALE 315',63:'Neotorch'}
both = {8,10,11,21,23,41,61,62,63,64,65}
chemo = {22,24,26,31,33,35,36,37,38,39,42,43,44,45,46,47,50,51,52,59}
immune = {25,27,28,29,30,32,34,40,48,49,53,54,55,56,57,58,60}
assert both|chemo|immune == rows.keys() and len(both)+len(chemo)+len(immune)==48
# 引文组只表明可能的方案。臂代号 C 为候选，未证实逐结局贡献。
links, facts = {}, {}
def add(i, field, value, depth, loc):
    k = f'S{i}/{field}'
    f = facts.setdefault(k,dict(value=value,version='0.4',sources=[]))
    assert f['value']==value
    f['sources'].append([depth,loc])

for i,x in rows.items():
    j=parent.get(i,i)
    group='化疗及化免' if i in both else '化疗' if i in chemo else '化免'
    loc=f'Sorin Results ¶2–5 ref.{i}'
    title=f'CSV ref.{i} title'
    kind='会议' if x['abstract']=='True' else '论文'
    assert (kind=='会议') == (i in {11,61,62,63,64,65})
    links[i]=dict(title=x['title'],type=kind,trial=j,name=names.get(j,'引文代理键'),
        basis=loc+(' + 同名试验题名' if i in {28,36} else ''),
        group=group,direct=i in both,arm='C 化疗候选' if i in chemo else '未细分',
        outcomes={o:'未知，未核森林图、更新替代及时点权重' for o in
                  ['切除','R0','主要病理缓解','病理完全缓解','无事件生存','总生存','不良事件']})
    add(i,'included',True,2,loc)
    add(i,'type',kind,2,loc)
    add(i,'candidate','C' if i in chemo else '?',2,loc)
    if re.search('randomi[sz]ed',x['title'],re.I):
        add(i,'random',True,0,title)

# 每条治疗事实含臂、时期和类别。A 仅指同一报道中的触发方案。
for i,pmid,section,props in [
 (22,26275735,'Methods 术前放化疗对照化疗',{'tx':['A','pre','CRT']}),
 (24,29502374,'Methods 突变86例，厄洛替尼组43例',{'population':'only','tx':['A','pre','target']}),
 (31,31885349,'Method 突变15例厄洛替尼，野生型16例化疗',{'population':'mixed','tx':['A','pre','target']}),
 (33,27566586,'摘要 Endostar 联合化疗，类别另判',{'tx':['A','pre','endo']}),
 (35,31194613,'入组条件与随机分配，厄洛替尼对化疗',{'population':'only','tx':['A','pre','target']}),
 (36,36823150,'更新报告入组与治疗，沿用母试验',{'population':'only','tx':['A','pre','target']}),
 (42,29217088,'Methods 手术后辅助厄洛替尼',{'tx':['C','post','target']}),
 (46,36059450,'Background/Methods 观察性，术前靶向9例，化疗16例',{'observational':True,'tx':['A','pre','target']})]:
    links[i]['abstract']=f'PMID {pmid} '+section
    for field,val in props.items():
        add(i,field,val,1,links[i]['abstract'])
        if (field=='tx' and i in (22,24,31,35,36,42)) or field=='observational':
            add(i,field,val,0,f'CSV ref.{i} title，按手册映射')
    if i in (24,35,36):
        add(i,'population','only',0,f'CSV ref.{i} title，候选总体，仅作线索')
for i in rows:
    links[i].setdefault('abstract','未逐篇核原摘要')
    if i in (11,61,62,63,64,65):
        links[i]['D5']=['更新' if i in parent else '直接比较试验会议报告',
                        names[parent.get(i,i)],'Results 与题名，试验数据和例外未裁定']
for c,loc in dict(P4='Selection EGFR only 节选',T1='Selection radiotherapy',
 T2='Selection molecular targeted',T3='Selection immune monotherapy',
 D2='结构摘要 Study Selection',D3='Selection retrospective',
 D5='Selection abstracts + 2023 meetings',D6='Selection publication types').items():
    add(0,c,True,1 if c=='D2' else 2,'Sorin 38512301 '+loc)

def dump(name,obj):
    (HERE/name).write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=1)+'\n',encoding='utf8')
if __name__=='__main__':
    dump('facts.json',facts)
    dump('links.json',links)
