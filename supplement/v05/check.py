"""已保存状态核验 → 临时空目录重建 → 生成故障注入。不会写回仓库。"""
from pathlib import Path
from collections import Counter
import sys,subprocess,tempfile,shutil
from inputs import D,OLD,read
from verify import check,EXPECTED,TRIPLES,require,same,gold

def execute(d,name,fail=''):
    p=subprocess.run([sys.executable,'-X','utf8','-B',str(d/name)],cwd=d,
                     capture_output=True,encoding='utf8')
    if fail:
        require(p.returncode!=0 and fail in p.stderr,name+' 未拒绝预期故障 '+p.stderr[-240:])
        print('注入后拒绝',fail)
    elif p.returncode:
        raise RuntimeError(name+' '+p.stderr)
    return p.stdout

def number_check(d):
    db=read(d/'facts.json')
    links=read(d/'links.json')
    summary=read(d/'summary.json')
    require(set(summary)==set(EXPECTED)|{'old','oldarm'},'情景集合')
    for m in EXPECTED:
        z=check(db,links,m,read(d/(m+'.json')))
        item=summary[m]
        same(item['triple'],list(TRIPLES[m]),m+' 三种计数')
        same(item['counts'],[z[x] for x in ['T','F','U','NA']],m+' 四态')
        atoms=[k for k,v in gold(m).items() if v=='T']
        reports={k.split('/')[0] for k in atoms}
        ids=[int(k[1:]) for k in reports]
        keys={ {11:10,28:27,36:35,64:8,65:8}.get(i,i) for i in ids}
        for k,vs in [('atoms',atoms),('reports',reports),('keys',keys)]:
            same(item[k],sorted(vs),m+' '+k)
    for m,v in [('old',[11,8,7]),('oldarm',[6,6,5])]:
        same(summary[m]['triple'],v,m)
    changes=read(d/'changes.json')
    same(changes['old-swap']['reports'],dict(lost=['S42'],added=[]),'等数报告差异')
    same(changes['old-swap']['atoms'],dict(lost=['S42/T2'],added=['S46/T2']),'等数成员差异')
    same(changes['pure-any']['atoms'],dict(lost=[],added=['S46/T3']),'单药情景')
    same(read(d/'reasons.json')['arm'],{'有据异臂':6,'候选未指定':84,'已指定但资料不足':52,
                                      '药物归类待定':1,'时窗外':1},'候选臂原因')
    for m,limits in [('record',[(.284,3.056),(.291,2.941)]),('pure',[(.284,3.056),(.291,2.941)]),
                     ('any',[(.490,3.571),(.532,3.289)])]:
        for j,t in enumerate(limits):
            rec=read(d/'clusters.json')[m][j]
            require(rec['clusters']==43-j and tuple(round(rec[k],3) for k in ['low','high'])==t,m+' 聚类')

def docs(paper,root,sup,parts):
    abstract=paper.split('## 摘要\n')[1].split('## 1 ')[0]
    same([s for s in abstract.splitlines() if s.startswith('**结果**')],['**结果**　'+parts['abstract']],'摘要计数')
    for label,doc in [('正文',paper),('README',root),('补充',sup)]:
        require(doc.count(parts['abstract'])==1,label+' 摘要')
    for k in ['table','contrast','clusters']:
        require(paper.count(parts[k])==1,'稿表 '+k)
    for row in (OLD/'tables.md').read_text(encoding='utf8').splitlines():
        if row.startswith(('| Ren |','| Fu |','| Chen |','| Lixa |')): require(row in paper,row)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('禁用优化模式')
    number_check(D)
    print('13 × 384 = 4992 个状态、前提、来源与等级通过，历史两模式另核计数')
    root=D.parents[1]
    parts=read(D/'parts.json')
    paper=next((root/'manuscript').glob('论文初稿*.md')).read_text(encoding='utf8')
    r=(root/'README.md').read_text(encoding='utf8')
    sup=(D.parent/'README.md').read_text(encoding='utf8')
    docs(paper,r,sup,parts)
    try: docs(paper.replace('6 份报告、5 个试验键','7 份报告、6 个试验键',1),r,sup,parts)
    except ValueError as exc: require(str(exc)=='摘要计数','错误异常')
    else: raise AssertionError('旧摘要通过')
    print('摘要、两份说明、稿表通过，旧摘要被拒绝')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)/'v05'
        d.mkdir()
        for f in D.glob('*.py'): shutil.copyfile(f,d/f.name)
        prev=d.parent/'v04'
        prev.mkdir()
        for f in OLD.glob('*.py'): shutil.copyfile(f,prev/f.name)
        for name in ['数据','审计报告']: shutil.copytree(OLD.parent/name,d.parent/name)
        for f in ['source.py','replay.py','verify.py','test_cases.py','tables.py']: execute(prev,f)
        for name in ['facts.json','links.json','grids.json','other.json','tables.md']:
            same((prev/name).read_text(encoding='utf8'),(OLD/name).read_text(encoding='utf8'),name)
        print('历史事实、映射、网格、扩展编码及表格重建一致')
        for f in ['inputs.py','engine.py','verify.py','probes.py','holdout.py','source_test.py','report.py']:
            stdout=execute(d,f)
            if f in ('probes.py','holdout.py','source_test.py'): print(stdout.strip())
        number_check(d)
        files={f.name for f in d.glob('*.json')}
        require(files=={f.name for f in D.glob('*.json')},'文件清单')
        for name in sorted(files|{'results.md'}):
            same((d/name).read_text(encoding='utf8'),(D/name).read_text(encoding='utf8'),name)
        print('空目录重建一致',len(files),'个 JSON 和 results.md')
        # 仅修改临时副本。先让错误生成器重建结果和表格，再交与独立核验。
        p=d/'engine.py'
        orig=p.read_text(encoding='utf8')
        marker='    return dict(active=a,grid=grid)'
        require(orig.count(marker)==1,'故障注入位置')
        for injection,reason in [
            ("    if mode=='record': grid['S31/P4']['state'],grid['S35/D3']['state']='U','F'",'record 坐标真值'),
            ("    if mode=='any': grid['S46/T3']['witnesses'].pop()",'any S46/T3 前提或状态说明')]:
            p.write_text(orig.replace(marker,injection+'\n'+marker),encoding='utf8')
            execute(d,'engine.py')
            execute(d,'report.py')
            execute(d,'verify.py',reason)
    print('核验完成')
