'use strict';
const el=id=>document.getElementById(id);
const q=el('TubeCodeTextBox');
let rows, sources;
function like(pattern){
  // Each chunk has fixed width. Match successive chunks without backtracking over %.
  const chunks=[];
  let part='';
  const escape=c=>'\\^$.*+?()[]{}|'.includes(c)?'\\'+c:c;
  for(let i=0;i<pattern.length;i++){
    const c=pattern[i];
    if(c==='%'){if(part)chunks.push(part);part=''}
    else if(c==='_')part+='[\\s\\S]';
    else if(c==='['){
      const j=pattern.indexOf(']',i+2+(pattern[i+1]==='^'));
      if(j<0)return ()=>false;
      part+='['+pattern.slice(i+1,j).replaceAll('\\','\\\\').replaceAll(']','\\]')+']';
      i=j;
    }else part+=escape(c);
  }
  if(part)chunks.push(part);
  let tests;
  try{tests=chunks.map(s=>new RegExp(s,'ig'))}catch{return ()=>false}
  return value=>{
    let pos=0;
    for(const re of tests){re.lastIndex=pos;if(!re.test(value))return false;pos=re.lastIndex}
    return true;
  };
}
// The SQL query tests each list in its original direction. The same
// sheet can appear in both passes, but only once per pass.
function search(term){
  const matches=like(term), hits=[];
  for(const equivalent of [false,true]){
    if(equivalent && term.replace(/^ +| +$/g,'').length<2) break;
    for(const [code,aliases,files] of rows){
      if(!(equivalent ? aliases.some(matches) : matches(' '+code+' '))) continue;
      for(const [system,path,id,spelling] of files){
        hits.push({code:spelling||code,brand:sources[id]||'',system,path,equivalent});
        if(hits.length===200)return hits;
      }
    }
  }
  return hits;
}
let results=[];
function render(page){
  const body=el('items'), pager=el('pager'), n=results.length;
  el('ResultsLabel').textContent='Found '+n+' data sheets';
  el('results').hidden=!n;
  el('empty').hidden=!!n;
  body.replaceChildren();pager.replaceChildren();
  for(const item of results.slice(page*10,page*10+10)){
    const tr=body.insertRow(), type=tr.insertCell();
    type.textContent=item.code;
    if(item.equivalent) type.append(' ',Object.assign(document.createElement('small'),{textContent:'(equivalent)'}));
    tr.insertCell().textContent=item.brand;
    tr.insertCell().textContent=item.system;
    const a=document.createElement('a');
    // Short-data codes containing "/" use "-" in the physical GIF name.
    const parts=item.path.split('/');
    const filename=parts.slice(3).join('-');
    if(parts[0]==='short' && parts.length>4) parts.splice(3,parts.length-3,filename);
    a.href='/'+parts.join('/');
    a.textContent=parts.at(-1);a.target='_blank';a.rel='noopener';
    tr.insertCell().append(a);
  }
  const pages=Math.ceil(n/10);
  if(pages<2)return;
  function control(label,i,edge=false){
    let button;
    if(edge){
      button=document.createElement('input');
      button.type='button';button.value=label;button.disabled=i===page;
    }else{
      button=document.createElement(i===page?'span':'a');
      button.textContent=label;
      if(i===page)button.setAttribute('aria-current','page');
      else button.href='#';
    }
    button.onclick=e=>{e.preventDefault();render(i)};
    if(label==='...')pager.append('\u00a0');
    pager.append(button,'\u00a0');
  }
  control('First',0,true);
  const start=Math.floor(page/10)*10;
  if(start)control('...',start-1);
  for(let i=start;i<Math.min(pages,start+10);i++)control(i+1,i);
  if(start+10<pages)control('...',start+10);
  control('Last',pages-1,true);
}
const hints=['PortugueseHints','InglishHints'];
hints.forEach((id,i)=>{
  el(id).querySelector('a').onclick=e=>{
    e.preventDefault();el(id).style.display='none';el(hints[1-i]).style.display='inline-block';
  };
});
let timer;
function update(){
  clearTimeout(timer);
  if (!rows) return;
  results=search(q.value);
  render(0);
}
q.oninput=()=>{clearTimeout(timer);timer=setTimeout(update,100)};
el('SearchForm').onsubmit=e=>{e.preventDefault();update();q.focus()};
// Revalidate the index on page load. All searches run locally thereafter.
async function loadDatabase(){
  try{
    const response=await fetch('database.json',{cache:'no-cache'});
    if(!response.ok)throw new Error('HTTP '+response.status);
    const data=await response.json();
    if(!Array.isArray(data.rows) || !data.rows.length || !data.sources)
      throw new Error('Invalid database.json');
    ({rows,sources}=data);
    update(); // Keep any text entered while the download was in progress.
  }catch(error){
    console.warn(error);
    rows=null;
    const retry=document.createElement('button');
    retry.type='button';
    retry.textContent='Retry';
    retry.onclick=()=>{
      el('ResultsLabel').textContent='Loading data sheets…';
      loadDatabase();
    };
    el('ResultsLabel').replaceChildren('Could not load data sheets. ',retry);
  }
}
const databaseReady=loadDatabase();

// The two languages share one editable file, independent of the catalog.
function applyDownloads({torrent,magnet}){
  if(!torrent || !magnet)throw new Error('Missing download links');
  const file=new URL(torrent,document.baseURI);
  if(!['http:','https:'].includes(file.protocol) || !/^magnet:\?/i.test(magnet) || !new URL(magnet).searchParams.has('xt'))
    throw new Error('Invalid links.json');
  for(const link of document.querySelectorAll('a[data-download]')){
    link.setAttribute('href',link.dataset.download==='torrent'?torrent:magnet);
  }
}
const downloadsReady=fetch('links.json',{cache:'no-store'})
  .then(response=>{
    if(!response.ok)throw new Error('Missing links.json');
    return response.json();
  })
  .then(applyDownloads)
  .catch(error=>{
    console.warn(error);
    for(const link of document.querySelectorAll('a[data-download]')){
      link.title=link.closest('#PortugueseHints')?'Link indisponível':'Link unavailable';
    }
  });
