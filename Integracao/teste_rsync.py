"""Teste isolado com rsync local. Não conecta ao espelho remoto nem ao SQL."""
import FrankSync as sync
import ctypes,tempfile,subprocess,sys,shutil,os,re
from types import SimpleNamespace
from pathlib import Path
root=Path(__file__).resolve().parents[1]
real_run=subprocess.run
def volume(d,label,*args):
    label.value="RocketExtra"
    return 1
ctypes.windll=SimpleNamespace(kernel32=SimpleNamespace(GetVolumeInformationW=volume))
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    sync.WEB=w=tmp/'Web'; sync.HERE=tmp;sync.ARCHIVE=tmp;sync.BIN=tmp
    sync.PYTHON=Path(sys.executable)
    upstream=tmp/'source'
    upstream.mkdir()
    shutil.copytree(root/'Web/vs_dbf',upstream/'vs_dbf')
    shutil.copytree(root/'Web/vs_dbf',w/'vs_dbf')
    shutil.copytree(root/'Web/search',w/'search')
    shutil.copytree(root/'Atualizador',tmp/'Atualizador')
    (upstream/'search-js').mkdir()
    (upstream/'search-js/index.html').write_text('must never be published')
    (upstream/'index.html').write_text('test mirror')
    (w/'index.html').write_text('old')
    (upstream/'search').mkdir()
    (upstream/'search/index.html').write_text('remote')
    (w/'obsolete').write_text('delete only in sandbox')
    f=upstream/'vs_dbf/sheets.dbf'
    with f.open('ab') as out:out.write(b'99999:TESTE-Z:tt:093/t/teste.pdf:093:1\r\n')
    db=w/'search/database.json'
    def static():
        return {p:p.read_bytes() for p in w.glob('search*/*') if p!=db}
    first=static()
    pattern=re.search(r"src=re.search\(r'(.+?)'",Path(sync.__file__).read_text())[1]
    host=pattern.rsplit('@',1)[1].split('/')[0].replace('\\','')
    (tmp/'dosync.bat').write_text('rsync://dummy@'+host+'/tubedata/*')
    sync.ORIGINAL=sync.digest(tmp/'dosync.bat')
    calls=[]
    def run(cmd,**kwargs):
        if cmd[0].endswith('rsync.exe'):
            step='preview' if '--dry-run' in cmd else 'transfer'
            calls.append(step)
            if fail==step:return subprocess.CompletedProcess(cmd,23,b'',b'test failure')
            flags=[x for x in cmd[1:-2] if not x.startswith(('--password-file','--contimeout','--timeout','--backup','--bwlimit'))]
            assert '--exclude=/search-js/' in flags and '--exclude=/search/' in flags
            r=real_run(['rsync']+flags+[str(upstream)+'/',str(w)+'/'],capture_output=True,env={**os.environ,'LC_ALL':'C'},check=True)
            r.stdout=re.sub(b'Number of files: [0-9]+',b'Number of files: 38000',r.stdout)
            return r
        if cmd[0].endswith('icacls.exe'):return
        calls.append('json')
        return real_run(cmd,**kwargs)
    subprocess.run=run
    shutil.disk_usage=lambda path:SimpleNamespace(free=50*1024**3)
    assert 'update_sql' not in vars(sync)
    assert sync.UPDATER_SHA256 == sync.digest(root/'Atualizador/gerar.py')
    for fail,expected in [('preview',['preview']),('transfer',['preview','transfer']),('ok',['preview','transfer','json']),('json',['preview','transfer'])]:
        calls.clear(); old=db.read_bytes()
        if fail=='json':(tmp/'Atualizador/gerar.py').write_text('raise Exception()')
        result=sync.main()
        assert result==int(fail!='ok') and calls==expected, (result,calls,(tmp/'RSynk.log').read_text()[-350:])
        assert static()==first
        if fail=='ok':
            assert old!=db.read_bytes() and b'TESTE-Z' in db.read_bytes() and not (w/'obsolete').exists()
        else:assert old==db.read_bytes()
        print(fail, calls, 'exit',result)
