const $=id=>document.getElementById(id);
let ticket, catalog=[], epoch=0;
function node(tag,text){const el=document.createElement(tag);if(text!=null)el.textContent=text;return el}
function reset(){
  epoch++; ticket=null; $('review').hidden=$('results').hidden=true;
  $('notice').textContent=''; $('submit').disabled=false;
}
function fill(q){reset();$('q').value=q;$('q').focus()}
const samples={
  'ASCII':'Show Mona Lisa as 64 column ASCII',
  'Crop & flip':'Mirror the left half of The Creation of Adam horizontally in 32 pixel art',
  'Brightness':'Show the three darkest paintings by Rembrandt',
  'Test refusal':'Delete all paintings'
};
for(const [name,q] of Object.entries(samples)){
  const b=node('button',name);b.type='button';b.onclick=()=>fill(q);$('examples').append(b);
}
$('q').oninput=$('variant').onchange=$('cancel').onclick=reset;
async function post(data){
  const res=await fetch('/query',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const reply=await res.json();
  if(!res.ok)throw Error(typeof reply.detail==='string'?reply.detail:'Check your request.');
  return reply;
}
$('ask').onsubmit=async e=>{
  e.preventDefault();reset();const current=epoch;
  $('submit').disabled=true;$('notice').textContent='Preparing preview…';
  try{
    const r=await post({question:$('q').value,variant:$('variant').value});
    if(current!==epoch)return;
    $('notice').textContent='';
    if(!r.approval){$('notice').textContent=r.status.toUpperCase()+' · '+r.message;return}
    ticket=r.approval;$('sql').textContent=r.sql;$('plan').textContent=r.plan;
    $('time').textContent=r.generation_ms+' ms · expires in 5 min';
    $('review').hidden=false;$('run').disabled=false;$('review').scrollIntoView({block:'nearest'});
  }catch(e){if(epoch===current)$('notice').textContent=e.message}
  finally{if(epoch===current)$('submit').disabled=false}
};
function link(text,href,file){
  const a=node('a',text);a.href=href;
  if(file)a.download=file;else{a.target='_blank';a.rel='noopener'}
  return a;
}
function render(result){
  const {rows,columns}=result, art=$('art');art.replaceChildren();
  const table=node('table');
  for(const [i,row] of [columns,...rows.slice(0,30)].entries()){
    const tr=node('tr');for(const v of row)tr.append(node(i?'td':'th',v));table.append(tr)
  }
  $('table').replaceChildren(table);
  const visual=columns[1]==='x';$('details').open=!visual;
  if(!rows.length)art.append(node('p','No matches in the collection.'));
  $('download').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(result)],{type:'application/json'}));
    link('',url,'querycanvas.json').click();setTimeout(()=>URL.revokeObjectURL(url),2000)
  };
  if(!visual)return;
  for(const id of new Set(rows.map(r=>r[0]))){
    const meta=catalog.find(a=>a.id===id), data=rows.filter(r=>r[0]===id);
    const w=1+Math.max(...data.map(r=>r[1])),h=1+data.at(-1)[2];
    art.append(node('h3',meta.title+' · '+meta.artist+' · '+meta.year));
    const pair=node('div');pair.className='pair';
    const img=node('img');img.src='/images/'+id+'.png';img.alt='Source thumbnail';pair.append(img);
    let href,ext;
    if(columns.length===4){
      const lines=Array.from({length:h},()=>Array(w).fill(' '));
      for(const [,x,y,c] of data)lines[y][x]=c;
      const text=lines.map(r=>r.join('')).join('\n');
      pair.append(node('pre',text));href='data:text/plain;charset=utf-8,'+encodeURIComponent(text);ext='txt'
    }else{
      const c=node('canvas');c.width=w;c.height=h;const ctx=c.getContext('2d');
      for(const [,x,y,r,g,b] of data){ctx.fillStyle='rgb('+[r,g,b].join(',')+')';ctx.fillRect(x,y,1,1)}
      pair.append(c);href=c.toDataURL();ext='png'
    }
    art.append(pair,link('Source',meta.source),link(meta.credit+' · '+meta.license,meta.license_url),link('Download '+w+' × '+h+' ↓',href,'art-'+id+'.'+ext));
  }
}
$('run').onclick=async()=>{
  const current=epoch;$('run').disabled=true;
  try{
    const r=await post({approval:ticket});if(current!==epoch)return;
    render(r.result);$('speed').textContent=r.result.rows.length+' rows · '+r.execution_ms+' ms';
    $('results').hidden=false;$('results').scrollIntoView()
  }catch(e){if(epoch===current){$('notice').textContent=e.message;$('notice').scrollIntoView()}}
};
function gallery(){
  $('grid').replaceChildren();
  for(const item of catalog){
    if(![item.title,item.artist,item.year,item.movement].join(' ').toLowerCase().includes($('filter').value.toLowerCase()))continue;
    const b=node('button',item.title),img=node('img');img.src='/images/'+item.id+'.png';img.alt='';img.loading='lazy';
    b.prepend(img);b.append(node('br'),node('small',item.artist));
    b.onclick=()=>{$('gallery').close();fill('Show '+item.title+' in 64 pixel art')};$('grid').append(b)
  }
}
$('browse').onclick=()=>{gallery();$('gallery').showModal()};
$('close').onclick=()=>$('gallery').close();$('filter').oninput=gallery;
fetch('/catalog').then(r=>r.json()).then(data=>{catalog=data;gallery()});
fetch('/health').then(r=>r.json()).then(h=>{
  if(h.model)for(const [v,name] of Object.entries({D:'Few-shot + grammar',C:'Grammar',B:'Few-shot',A:'Zero-shot'}))
    $('variant').add(new Option('Qwen '+v+' · '+name,v));
  if(!h.database)$('notice').textContent='Run python seed.py first.';
});
