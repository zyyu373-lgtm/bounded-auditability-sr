"""在无预置 v04 派生文件的副本中再生，核对提交物与稿表。"""
from pathlib import Path
import subprocess,sys,tempfile,shutil,json
here=Path(__file__).resolve().parent
if not __debug__: raise RuntimeError('禁止优化模式')
def call(d,name):
    subprocess.run([sys.executable,'-B','-X','utf8',str(d/(name+'.py'))],cwd=d,check=True)
call(here,'verify')
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)/'v04'
    d.mkdir()
    for f in here.glob('*.py'): shutil.copyfile(f,d/f.name)
    for n in ['数据','审计报告']: shutil.copytree(here.parent/n,d.parent/n)
    for script in ['source','replay','verify','test_cases','tables']: call(d,script)
    assert {f.name for f in d.glob('*.json')}=={f.name for f in here.glob('*.json')}
    for f in list(d.glob('*.json'))+[d/'tables.md']:
        assert f.read_text(encoding='utf8')==(here/f.name).read_text(encoding='utf8'),f
    paper=next((here.parents[1]/'manuscript').glob('论文初稿*.md')).read_text(encoding='utf8')
    for row in (d/'tables.md').read_text(encoding='utf8').split('###')[0].splitlines():
        if row.startswith('|'): assert row in paper,row
    t=json.loads((d/'traces.json').read_text(encoding='utf8'))
    assert set(t['record'])==set('S22/T1 S24/P4 S24/T2 S31/T2 S35/P4 S35/T2 S36/P4 S36/T2 S46/D2 S46/T2'.split())
    assert len(t['arm'])==4 and len(t['strict'])==16
    print('清洁重建、版本内全部派生文件和正文网格表一致')
