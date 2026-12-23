"""Atualiza somente Web/search/database.json após o rsync do Frank."""
import argparse
import gzip
import json
import os
import re
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

def key(code):
    return code[:15].rstrip(' ').upper()

def order(code):
    return code.replace('-', '').replace('½','0~'),code

def build(folder, state):
    def read(name, sep=':'):
        lines=(folder/(name+'.dbf')).read_text('cp1252').splitlines()
        if not lines or any(not line for line in lines):
            raise ValueError(name)
        return [line.split(sep) for line in lines]
    sources={x['i']:x['n'] for x in state['sources']}
    sources.update({int(i):n for i,n in read('sources','=')})
    eq={(x['c'],x['a']):None for x in state['equiv']}
    for _,_,code,aliases in read('equivalent'):
        if aliases:
            eq[code[:15],aliases.replace('  ',' ')]=None
    aliases={}
    for code,text in eq:
        aliases.setdefault(key(code),{})[text]=None
    sheets={}
    def add(code,system,path,src):
        if not code or '..' in path or '/./' in path or not re.fullmatch(
            r'(sheets|short)/[0-9]+/(?:[A-Za-z0-9_~.-]+/)+[A-Za-z0-9_~. -]+\.(pdf|gif)',path,re.I):
            raise ValueError(path)
        k=(key(code),path.upper())
        old=sheets.get(k)
        if old and not system and path.startswith('short/'):
            system=old['s']
        sheets[k]=dict(c=old['c'] if old else code[:15],s=system,p=old['p'] if old else '/'+path,i=int(src))
    for x in state['sheets']:
        add(x['c'],x.get('s',''),x['p'].removeprefix('/'),x['i'])
    for _,code,system,path,src,_ in read('sheets'):
        add(code,system,'sheets/'+path,src)
    for name in ('vademecum','short'):
        for code,*paths in read(name):
            if not paths or (name=='short' and len(paths)!=1):
                raise ValueError(code)
            for path in paths:
                add(code,'','short/'+path,path.split('/')[0])
    by_code={}
    for (code,_),sheet in sheets.items():
        by_code.setdefault(code,[]).append(sheet)
    rows=[]
    for code in sorted(by_code,key=order):
        group=by_code[code]
        default=next((x['s'] for x in group if x['s']),'')
        label=group[0]['c']
        files=[]
        for x in group:
            x["s"]=x["s"] or default
        for x in sorted(group,key=lambda x:(x['s'].upper(),x['p'].upper())):
            files.append([x['s'],x['p'][1:],x['i']]+([x['c']] if x['c']!=label else []))
        rows.append([label,list(aliases.get(code,{})),files])
    # Keep aliases for parts without a sheet yet, as in the incremental importer.
    for code in sorted(aliases.keys() - by_code.keys(), key=order):
        rows.append([code, list(aliases[code]), []])
    return dict(sources=sources, rows=rows)

def previous(database):
    if not database.exists():
        return json.loads(gzip.decompress((HERE/'base-inicial.json.gz').read_bytes()))
    catalog = json.loads(database.read_bytes())
    if not catalog['rows'] or not catalog['sources']:
        raise ValueError('Índice anterior vazio. Confira o backup antes de prosseguir.')
    state = dict(sources=[dict(i=int(i), n=n) for i,n in catalog['sources'].items()],
                 sheets=[], equiv=[])
    for code, aliases, files in catalog['rows']:
        for text in aliases:
            state['equiv'].append(dict(c=code, a=text))
        for system, path, source, *spelling in files:
            state['sheets'].append(dict(c=spelling[0] if spelling else code,
                                        s=system, p='/'+path, i=source))
    return state

def generate(web):
    folder = web/'vs_dbf'
    database = web/'search'/'database.json'
    catalog = build(folder, previous(database))
    data = json.dumps(catalog, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    count = sum(len(row[2]) for row in catalog['rows'])
    print(len(catalog['rows']), 'códigos,', count, 'fichas.')
    if database.exists() and database.read_bytes() == data:
        print('Sem mudanças. Índice mantido.')
        return
    # Same-directory replacement avoids a partially served JSON on failure.
    tmp = tempfile.NamedTemporaryFile(dir=database.parent, prefix='.db-', suffix='.tmp', delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp.name, database)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    print('Atualizado', database)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--web', type=Path, default=HERE.parent/'Web',
                        help='Raiz alternativa do espelho para testes')
    generate(parser.parse_args().web)
