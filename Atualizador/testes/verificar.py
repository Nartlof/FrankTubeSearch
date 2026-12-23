"""Compara os resultados do site com a referência do SQL da data da migração."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from functools import partial
import shutil, gzip, json, subprocess, tempfile, sys, os, html
base=Path(__file__).resolve().parent
site=base.parents[1]/'Web'/'search'
src=(site/'index.html').read_text('utf8')
pairs=json.loads(gzip.decompress((base/'referencia.json.gz').read_bytes()))
terms=[p[0] for p in pairs]
code="""
Promise.all([databaseReady,downloadsReady]).then(()=>{
if(!rows || document.querySelectorAll('a[data-download][href]').length!==4) throw Error('loading');
for(const edition of ['old','new']){
 const links={torrent:'https://example.org/'+edition+'.torrent',magnet:'magnet:?xt=urn:btih:example&dn='+edition};
 applyDownloads(links);
 for(const lang of hints){
   for(const key of ['torrent','magnet']){
     const a=el(lang).querySelector('[data-download='+key+']');
     if(a.getAttribute('href')!==links[key])throw Error('download '+lang+' '+key);
   }
 }
}
q.value=' ECC83 ';el('SearchForm').requestSubmit();
const controls=document.querySelectorAll('#pager a');
if(controls.length!==2)throw Error('pages');
controls[0].click();
if(!el('items').innerText.includes('12AX7 (equivalent)'))throw Error('page2');
el('InglishHints').querySelector('a').click();
if(el('PortugueseHints').style.display==='none')throw Error('lang');
document.body.textContent=JSON.stringify(TERMS.map(t=>search(t).map(r=>[r.code,+r.equivalent,r.system,'/'+r.path,r.brand])));
}).catch(err=>document.body.textContent='Falha: '+err);
""".replace('TERMS',json.dumps(terms))
with tempfile.TemporaryDirectory() as tmp:
    public=Path(tmp)/'site'
    public.mkdir()
    for name in ('database.json','links.json','search.js'):
        shutil.copyfile(site/name,public/name)
    test=public/'teste.html'
    test.write_text(src.replace('</body>','<script>'+code+'</script></body>'),'utf8')
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(public)))
    Thread(target=server.serve_forever,daemon=True).start()
    cmd=[sys.argv[1] if len(sys.argv)>1 else 'chromium','--user-data-dir='+tmp+'/perfil',
         '--headless','--disable-gpu','--disable-background-networking','--no-first-run',
         '--disable-extensions','--virtual-time-budget=5000','--dump-dom',
         'http://127.0.0.1:'+str(server.server_port)+'/teste.html']
    dom=subprocess.check_output(cmd,timeout=60,env=dict(os.environ,XDG_CONFIG_HOME=tmp+'/cfg',XDG_CACHE_HOME=tmp+'/cache')).decode()
    server.shutdown()
    server.server_close()
    lines=json.loads(html.unescape(dom.split('<body>')[-1].split('</body>')[0]))
if len(lines)!=len(pairs):sys.exit('Faltam consultas')
changed=[term for value,(term,expected) in zip(lines,pairs) if value!=expected]
if changed:sys.exit('Resultados diferentes da referência inicial em '+repr(changed))
print(len(lines),'consultas e',sum(map(len,lines)),'linhas iguais ao SQL, na mesma ordem.')
