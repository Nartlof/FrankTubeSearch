"""Lattepanda4: Frank mirror and JavaScript catalog."""
import os, re, shutil, hashlib, datetime, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = Path(r'C:\Program Files\cwrsync\bin')
WEB = Path(r'D:\Shared\Internet\Frank\Web')
ARCHIVE = Path(r'D:\LP4-Frank-Rollback')
PYTHON = Path(r'C:\Program Files\Python313\python.exe')
RUN = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
ORIGINAL = 'b15a7b0323faa0b37d2afac24ea4badd82b014a2881c56ed7f77daa9d08c9496'
UPDATER_SHA256 = '5b5a010e606f8711ceb0503de05731a7304afd32693acb5ce54c951311e1bb6c'

def log(text):
    with (HERE/'RSynk.log').open('a',encoding='utf8') as f:
        print(datetime.datetime.now().isoformat(timespec='seconds'), text, file=f)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def ensure(ok, message):
    if not ok: raise RuntimeError(message)

def sync():
    import ctypes
    label=ctypes.create_unicode_buffer(256)
    ensure(ctypes.windll.kernel32.GetVolumeInformationW('D:\\',label,256,None,None,None,None,0)
           and label.value=='RocketExtra','wrong D: volume')
    for p in [*WEB.parents, WEB, ARCHIVE]:
        ensure(p.is_dir() and not p.is_junction() and not p.is_symlink(), 'unexpected path '+str(p))
    ensure((WEB/'index.html').is_file() and (WEB/'vs_dbf'/'sheets.dbf').is_file(), 'mirror missing')
    bat=BIN/'dosync.bat'
    ensure(digest(bat)==ORIGINAL,'source definition changed')
    src=re.search(r'rsync://[^\s/@]+@frank\.pocnet\.net/tubedata/\*',bat.read_text('latin1')).group()
    flags=['-WrHtz','--no-perms','--itemize-changes','--stats','--password-file=rsyncpass.txt',
           '--bwlimit=2m','--contimeout=45','--timeout=180','--delete-delay','--max-delete=100',
           '--backup','--backup-dir=/cygdrive/d/LP4-Frank-Rollback/'+RUN]
    excluded=['varia','/search/','/search-js/','/.well-known/','/App_Data/','/App_Themes/','/aspnet_client/',
              '*.exe','*.config','*.bat','*.cmd','*.ps1','*.dll','*.asp*','*.php*','*.ashx','*.js','*.vb','*.py','*.lnk','*;*']
    flags += ['--exclude='+x for x in excluded]
    env=dict(os.environ,PATH=str(BIN)+';'+os.environ['PATH'],LC_ALL='C')
    for test in [True,False]:
        cmd=[str(BIN/'rsync.exe')]+flags+(['--dry-run'] if test else [])+[src,'/cygdrive/d/shared/internet/Frank/Web/']
        result=subprocess.run(cmd,cwd=BIN,env=env,capture_output=True,timeout=10800)
        msg=(result.stdout+b'\n'+result.stderr).decode('utf8','replace').replace(src,'[Frank]').replace(src.split('@')[0][8:]+'@','[user]@')
        phase='preview' if test else 'transfer'
        (HERE/(phase+'.log')).write_text(msg,encoding='utf8')
        ensure(result.returncode==0,phase+' rsync exit='+str(result.returncode))
        def stat(name):
            m=re.search('^'+re.escape(name)+r': ([0-9,]+)',msg,re.M)
            ensure(m,'missing rsync stats: '+name)
            return int(m[1].replace(',',''))
        n,removed,size=(stat(k) for k in ('Number of files','Number of deleted files','Total transferred file size'))
        log(f'{phase} files={n} deleted={removed} transfer={size} bytes')
        ensure(n>=35000 and removed<=100 and size<shutil.disk_usage(WEB).free-5*1024**3,'unsafe plan')
        if not test:
            for row in msg.splitlines():
                if not row.startswith('>f'):continue
                rel=Path(row[12:])
                if rel.is_absolute() or rel.drive or '..' in rel.parts or not rel.parts: continue
                file=WEB/rel
                if file.is_file() and file.resolve().is_relative_to(WEB) and not file.is_symlink():
                    subprocess.run([r'C:\Windows\System32\icacls.exe',str(file),'/reset','/L','/Q'],check=True,capture_output=True)

def read_dbf(folder):
    def lines(name,minimum,cols,sep=':'):
        path=folder/(name+'.dbf')
        ensure(path.stat().st_size<16000000 and not path.is_symlink(),name+' size')
        data=path.read_bytes().decode('cp1252').splitlines()
        ensure(len(data)>=minimum,name+' incomplete')
        for line in data:
            values=line.split(sep)
            ensure(len(values)>=cols,name+' fields')
            yield values
    sources=[(int(i),name) for i,name in lines('sources',150,2,'=')]
    eq=[(a[2][:15],a[3].replace('  ',' ')) for a in lines('equivalent',18000,4) if a[3]]
    sheets=[]
    def add(code,system,path,num):
        ensure(code and 0<len(path)<=50 and '..' not in path and '\\' not in path,'invalid sheet')
        sheets.append((code[:15],system,path,int(num)))
    for a in lines('sheets',18000,5):
        add(a[1],a[2],'/sheets/'+a[3],a[4])
    for name,minimum in [('vademecum',10000),('short',2000)]:
        for code,*paths in lines(name,minimum,2):
            for p in paths:
                add(code,'','/short/'+p,p.split('/')[0])
    return sources,eq,sheets

def update_json():
    updater = WEB.parent / 'Atualizador' / 'gerar.py'
    catalog = WEB / 'search' / 'database.json'
    for path in (updater.parent, updater, catalog.parent, catalog, WEB/'vs_dbf'):
        ensure(not path.is_symlink() and not path.is_junction(), 'unexpected path '+str(path))
    # The Windows task has more privileges than SMB users. Execute only the
    # reviewed bytes from the installed updater, without reopening the file.
    source = updater.read_bytes()
    ensure(hashlib.sha256(source).hexdigest() == UPDATER_SHA256,
           'gerar.py changed: review before updating UPDATER_SHA256')
    run = ("import sys; sys.argv=sys.argv[1:]; __file__=sys.argv[0]; "
           "exec(compile(sys.stdin.buffer.read(), __file__, 'exec'))")
    log('database.json start '+str(updater))
    result = subprocess.run([str(PYTHON), '-I', '-X', 'utf8', '-c', run, str(updater)],
                            input=source, cwd=HERE, capture_output=True, timeout=300)
    if result.returncode:
        # Avoid including raw catalog records in the log.
        lines = result.stderr.decode('utf8','replace').splitlines()
        error = lines[-1].split(':',1)[0][:60] if lines else 'no error details'
        raise RuntimeError(f'gerar.py exit={result.returncode} {error}')
    ensure(catalog.is_file() and catalog.stat().st_size>0, 'missing database.json')
    log('database.json OK: '+' '.join(result.stdout.decode('utf8','replace').split())[:250])

def main():
    phase='start'
    try:
        log('START '+RUN)
        phase='rsync'
        sync()
        phase='validate'
        rows=read_dbf(WEB/'vs_dbf')
        log('parsed rows='+str([len(r) for r in rows]))
        phase='database.json'
        update_json()
        log('OK '+RUN)
        return 0
    except Exception as err:
        log_failure(phase,err)
        return 1

def log_failure(phase,err):
    import traceback
    line=traceback.extract_tb(err.__traceback__)[-1].lineno
    details=str(err)[:200] if isinstance(err,RuntimeError) else str(getattr(err,'errno',''))
    log(f'FAILED {phase} line={line} {type(err).__name__} '+details)

if __name__=='__main__':
    raise SystemExit(main())
