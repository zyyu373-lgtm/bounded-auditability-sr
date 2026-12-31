"""来源快照。与生产判定和参考坐标分离。"""
from pathlib import Path
from hashlib import sha256
import json

D=Path(__file__).resolve().parent
OLD=D.parent/'v04'
def encode(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,allow_nan=False,separators=(',',':'))
def read(f):
    def unique(pairs):
        obj=dict(pairs)
        if len(obj)!=len(pairs): raise ValueError('重复键')
        return obj
    return json.loads(f.read_text(encoding='utf8'),object_pairs_hook=unique)
def save(name,x):
    # 按顶层键分行，便于查看逐格差异。
    text=('{\n'+',\n'.join(' '+encode(k)+': '+encode(x[k]) for k in sorted(x))+'\n}'
          if isinstance(x,dict) else json.dumps(x,ensure_ascii=False,indent=1,sort_keys=True))
    if name.endswith('.json') and isinstance(x,dict) and 'grid' in x:
        text=json.dumps(x,ensure_ascii=False,sort_keys=True,indent=1)
    (D/name).write_text(text+'\n',encoding='utf8')
def digest(x):
    return sha256(encode(x).encode()).hexdigest()

MODES='record arm title strict alltime endo swap random pure pure_arm any any_arm arm22'.split()
CR='P4 D2 D3 T1 T2 T3 D5 D6'.split()
GUID='Gu 2022 doi:10.3389/fimmu.2022.938269'
def assemble():
    raw=read(OLD/'facts.json')
    links=read(OLD/'links.json')
    db={}
    for k,f in raw.items():
        if f['version']!='0.4': raise ValueError(k)
        if k.endswith('/tx'):
            k+='/primary'
            f['value'].append('arm')
        db[k]=dict(value=f['value'],sources=sorted(f['sources']),version='0.5',origin='0.4')
    def new(key,value,loc):
        db[key]=dict(value=value,sources=[loc],version='0.5',origin='0.5')
    new('S46/population','mixed',[2,GUID+' p4 表1 Gene status，野生型与突变并存'])
    for name in ['pembrolizumab','sintilimab']:
        new('S46/tx/'+name,['B','pre','mono','patient'],[2,GUID+' p3 Results Patient characteristics '+name+' 单药1例'])
    db['S46/tx/primary']['sources'].append([2,GUID+' p3 Results 术前靶向9例'])
    new('S22/closed',['C','pre'],[1,'PMID 26275735 Methods 对照组术前单纯化疗'])
    contrasts={
      '22':['放化疗，含44 Gy放疗','术前单纯化疗','26275735 Methods'],
      '24':['厄洛替尼','培美曲塞加顺铂','29502374 Methods'],
      '31':['突变组厄洛替尼','野生型含顺铂双药','31885349 Method'],
      '35':['厄洛替尼','吉西他滨加顺铂','31194613 Patients and Methods'],
      '36':['厄洛替尼','吉西他滨加顺铂','36823150 Abstract，更新'],
      '46':['靶向组','化疗组','36059450 Methods，手术集']}
    for i,x in contrasts.items():
        new('S'+i+'/contrast',x[:2],[1,'PMID '+x[2]])
    links['46']['Gu']={
      'order':['化疗','免疫','靶向'],
      'baseline':[53,19,25,9,'p4 表1'],
      'surgery':[49,16,24,9,'p1 摘要 Methods'],
      'narrative':[53,16,25,9,'p3 Results 化疗数与表不符，保留差异'],
      'overlap':['8','p3 Results，化疗及免疫组均有 CheckMate 816 参与者，结局贡献未核'],
      'source':GUID}
    return db,links
if __name__=='__main__':
    db,links=assemble()
    save('facts.json',db)
    save('links.json',links)
    print(digest(db),digest(links))
