"""Exercita mudanças, histórico e falhas numa cópia descartável do espelho."""
from pathlib import Path
import json, shutil, subprocess, sys, tempfile
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as tmp:
    web=Path(tmp)/'Web'
    site=web/'search'
    shutil.copytree(root/'Web/search',site)
    inputs=web/'vs_dbf'
    inputs.mkdir()
    for name,data in {
        'sources':'998=Fabricante de teste',
        'equivalent':'1:1:ZZ_TEST: NOVO ',
        'sheets':'1:ZZ_TEST:tt:998/z/test.pdf:998:10',
        'vademecum':'ZZ_TEST:998/z/short.pdf',
        'short':'ZZ_TEST:998/z/test.gif'
    }.items():
        (inputs/(name+'.dbf')).write_text(data+'\n',encoding='cp1252')
    db=site/'database.json'
    for name in ('index.html','links.json','web.config','search.js'):
        with (site/name).open('ab') as f:f.write(b'\n  ')
    def snapshot():
        return {p.name:(p.read_bytes(),p.stat().st_mtime_ns) for p in site.iterdir() if p!=db}
    before=snapshot()
    cmd=[sys.executable,str(root/'Atualizador/gerar.py'),'--web',str(web)]
    subprocess.run(cmd,check=True)
    data=json.loads(db.read_bytes())
    row=next(r for r in data['rows'] if r[0]=='ZZ_TEST')
    assert len(row[2])==3 and ' NOVO ' in row[1]
    assert snapshot()==before
    previous=db.read_bytes(),db.stat().st_mtime_ns
    subprocess.run(cmd,check=True)
    assert (db.read_bytes(),db.stat().st_mtime_ns)==previous
    (inputs/'sheets.dbf').write_text('invalido')
    assert subprocess.run(cmd,stderr=subprocess.PIPE).returncode!=0
    assert (db.read_bytes(),db.stat().st_mtime_ns)==previous and snapshot()==before
    print('Edições manuais preservadas e falha de importação sem danos.')
