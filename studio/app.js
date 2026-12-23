'use strict';
const $=id=>document.getElementById(id);
const paths={
  keys:'M2 5h20v14H2z M6 9h.2M10 9h.2M14 9h.2M18 9h.2M6 12h.2M10 12h.2M14 12h.2M18 12h.2M8 15h8',
  expand:'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
  movie:'M3 5h14v14H3z M17 10l5-3v10l-5-3',
  play:'M7 4l13 8-13 8Z',pause:'M7 4v16m10-16v16',
  prev:'M6 5v14m12-14L8 12l10 7Z',next:'M18 5v14M6 5l10 7-10 7Z',
  mute:'M3 9h4l5-5v16l-5-5H3z M16 9l6 6m0-6-6 6',
  sound:'M3 9h4l5-5v16l-5-5H3z M16 9q3 3 0 6M19 6q6 6 0 12',
  reset:'M3 5v6h6 M3 11a9 9 0 1 1 2 7',
  eye:'M2 12Q12 -3 22 12Q12 27 2 12Z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  film:'M3 4h18v16H3z M7 4v16M17 4v16M3 9h4M3 15h4M17 9h4M17 15h4',
  wave:'M2 12h4l3-8 5 16 3-10 2 2h3',
  parade:'M3 7v10M7 4v16M11 8v10M15 5v11M19 8v12M22 11v6',
  save:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'
};
function icon(el,key){
  el.innerHTML='<svg viewBox="0 0 24 24" fill="'+(['play','prev','next'].includes(key)?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[key]+'"/></svg>';
}
document.querySelectorAll('[data-ico]').forEach(el=>icon(el,el.dataset.ico));
const headers={'X-Session':document.querySelector('meta[name=session]').content};
async function api(path,data,binary=false){
  const res=await fetch('/'+path,{headers,method:data?'POST':'GET',body:data?JSON.stringify(data):undefined});
  if(!res.ok) throw Error((await res.json()).error || 'Sessão indisponível.');
  return binary?res.arrayBuffer():res.json();
}
let notice;
function toast(msg){
  clearTimeout(notice);$('toast').textContent=msg;$('toast').hidden=false;
  notice=setTimeout(()=>$('toast').hidden=true,3300);
}
const W=768,H=432,N=W*H,block=6;
const ctx=$('view').getContext('2d',{alpha:false}),frame=ctx.createImageData(W,H);
const scopeW=768,scopeH=192;
function scope(id){
  const c=$(id).getContext('2d',{alpha:false});
  for(const code of [1023,768,512,256,0]){
    const s=document.createElement('span');s.textContent=code;s.style.top=(100-code/1023*100)+'%';
    $(id).parentElement.append(s);
  }
  return {c,img:c.createImageData(scopeW,scopeH),hist:new Uint16Array(scopeW*scopeH)};
}
const wave=scope('wave'),parade=scope('parade');
const thresholds=[0,52,205,410,614,768,921,1003];
const palette=['54268E','2846BC','1282CE','31C3B2','A9B4B7','F2D04B','F38935','E92949'].map(h=>parseInt(h,16));
thresholds.forEach((min,i)=>{
  const s=document.createElement('span');s.style.backgroundColor='#'+palette[i].toString(16).padStart(6,'0');
  s.textContent=min;s.title=min+' – '+((thresholds[i+1]||1024)-1);$('legend').append(s);
});
const levels=new Float64Array(1024),zone=new Uint32Array(1024),bins=new Int32Array(1024);
for(let i=0;i<1024;i++){
  levels[i]=i<452?(i/650)**3-.0075:Math.exp((i-619)/150);
  zone[i]=palette[thresholds.filter(t=>i>=t).length-1];bins[i]=(191-Math.floor(i*192/1024))*768;
}
const logTable=new Float32Array(65537), displayTable=new Float32Array(65537);
for(let i=0;i<logTable.length;i++){
  const v=i/4096-.01;
  logTable[i]=.224282*Math.log10(1+155.975327*(v+.01));
  const t=i/2048, mapped=t/(t+.70);
  displayTable[i]=mapped<.018?4.5*mapped:1.099*Math.pow(mapped,.45)-.099;
}
const index=x=>Math.min(65536,Math.max(0,Math.round((x+.01)*4096)));
const display=x=>displayTable[Math.max(0,Math.min(65536,Math.round(x*2048)))];
const clamp=x=>Math.min(1023,Math.max(0,Math.round(x)));
const profile=()=>document.querySelector('input[name=profile]:checked').value;
let cube=null;
function readCube(text){
  let size=0,data=null,k=0;
  for(let line of text.split(/\r?\n/)){
    line=line.split('#')[0].trim();if(!line)continue;
    const words=line.split(/\s+/),tag=words[0];
    if(tag==='TITLE')continue;
    if(tag==='LUT_3D_SIZE'){
      size=Number(words[1]);
      if(data||words.length!==2||!Number.isInteger(size)||size<2||size>65)throw Error('Use uma LUT 3D de 2 a 65 pontos.');
      data=new Float32Array(3*size**3);continue;
    }
    if(tag==='DOMAIN_MIN'||tag==='DOMAIN_MAX'){
      if(words.length!==4||words.slice(1).some(v=>Number(v)!==(tag==='DOMAIN_MIN'?0:1)))throw Error('A LUT precisa usar o domínio 0 a 1.');
      continue;
    }
    if(!data||words.length!==3||k+3>data.length)throw Error('Estrutura .cube inválida.');
    for(const word of words){
      const x=Number(word);if(!Number.isFinite(x)||Math.abs(x)>65504)throw Error('Amostra de LUT inválida.');
      data[k++]=x;
    }
  }
  if(!data||k!==data.length)throw Error('LUT incompleta.');
  return {size,data};
}
function applyLut(r,g,b,d,j){
  const n=cube.size,t=cube.data,m=n-1;
  r=Math.max(0,Math.min(1,r))*m;g=Math.max(0,Math.min(1,g))*m;b=Math.max(0,Math.min(1,b))*m;
  const x=Math.min(m-1,r|0),y=Math.min(m-1,g|0),z=Math.min(m-1,b|0);
  const u=r-x,v=g-y,w=b-z,dy=3*n,dz=3*n*n;
  let p=3*(x+n*y+n*n*z);
  for(let a=0;a<3;a++,p++){
    const f=(1-v)*(t[p]*(1-u)+t[p+3]*u)+v*(t[p+dy]*(1-u)+t[p+dy+3]*u);
    const q=p+dz;
    const l=(1-v)*(t[q]*(1-u)+t[q+3]*u)+v*(t[q+dy]*(1-u)+t[q+dy+3]*u);
    d[j+a]=255*((1-w)*f+w*l);
  }
}
function drawScope(s,rgb){
  const d=s.img.data,h=s.hist;
  for(let i=0;i<h.length;i++){
    const x=i%768,y=(i/768)|0,j=i*4;
    const stripe=x%(rgb?256:96)===0||y%48===0||y===191;
    const base=stripe?46:13,a=h[i]?Math.min(222,55+Math.sqrt(h[i])*34):0;
    d[j]=base+a*(rgb?(x<256?1:x<512?.23:.34):.29);
    d[j+1]=base+2+a*(rgb?(x<256?.33:x<512?1:.58):1);
    d[j+2]=base+6+a*(rgb?(x<256?.36:x<512?.56:1):.83);
    d[j+3]=255;
  }
  s.c.putImageData(s.img,0,0);
}
let pixels,frameNumber=0;
function render(){
  if(!pixels)return;
  const d=frame.data,mode=$('lut').value,fc=$('fc').checked,zebra=$('zebra').checked;
  const threshold=Math.round(Number($('cut').value)*1023/100),red=profile()==='rwg';
  const gain=2**Number($('exposure').value);
  const hist=wave.hist,rgb=parade.hist;hist.fill(0);rgb.fill(0);
  let count=0;
  for(let y=0,i=0;y<H;y++){
    const off=N+(y>>1)*(W>>1);
    for(let x=0;x<W;x++,i++){
      const j=i*4,l=pixels[i],p=off+(x>>1),u=pixels[p]-512,v=pixels[p+N/4]-512;
      const r=clamp(l+1.5748*v),g=clamp(l-.187324*u-.468124*v),b=clamp(l+1.8556*u);
      const h=(x/3)|0;
      hist[bins[l]+x]++;rgb[bins[r]+h]++;rgb[bins[g]+h+256]++;rgb[bins[b]+h+512]++;
      if(l>=threshold)count++;
      d[j+3]=255;
      if(zebra&&l>=threshold&&((x+y)%12)<6){
        d[j]=d[j+1]=d[j+2]=(x+y)%12<3?255:5;continue;
      }
      if(fc){
        const c=zone[l];d[j]=c>>16;d[j+1]=(c>>8)&255;d[j+2]=c&255;continue;
      }
      let rr=r/1023,gg=g/1023,bb=b/1023;
      if(mode==='709'){
        const lr=levels[r]*gain,lg=levels[g]*gain,lb=levels[b]*gain;
        rr=display(1.66049*lr-.58764*lg-.07285*lb);
        gg=display(-.12455*lr+1.1329*lg-.00835*lb);
        bb=display(-.01815*lr-.10058*lg+1.11873*lb);
      }else if(red){
        const a=levels[r],b1=levels[g],c=levels[b];
        rr=logTable[index(.853263076*a+.079694697*b1+.067042227*c)];
        gg=logTable[index(.029375135*a+.809195135*b1+.161429730*c)];
        bb=logTable[index(.051575044*a+.208096470*b1+.740328486*c)];
      }
      if(mode==='custom'&&cube)applyLut(rr,gg,bb,d,j);
      else {d[j]=255*rr;d[j+1]=255*gg;d[j+2]=255*bb;}
    }
  }
  ctx.putImageData(frame,0,0);drawScope(wave,false);drawScope(parade,true);
  $('level').textContent=(100*count/N).toFixed(1).replace('.',',')+'% ≥ '+threshold;
  $('look').textContent=fc?'FALSE COLOR':mode==='709'?'REC.709 · PRÉVIA':mode==='custom'?'LUT 3D':red?'LOG3G10':clip.demo?'TESTE':'N-LOG';
  $('legend').classList.toggle('active',fc);
}
let clips=[],clip,id=0,begin=0,end=0,playing=false,recording=false,exporting=false;
let version=0,request=0,startTime=0,firstFrame=0,lastTick=0,shown=0;
const audio=new Audio();audio.muted=true;
let cache=new Map();
const pad=n=>String(n).padStart(2,'0');
function tc(n){
  const f=Math.round(clip.fps);
  return [Math.floor(n/(f*3600)),Math.floor(n/(f*60))%60,Math.floor(n/f)%60,n%f].map(pad).join(':');
}
function updateRange(){
  $('beg').textContent=tc(begin);$('finish').textContent=tc(end);
  $('selected').style.left=100*begin/clip.frames+'%';$('selected').style.right=100*(clip.frames-1-end)/clip.frames+'%';
  $('duration').textContent=((end-begin+1)/clip.fps).toFixed(2).replace('.',',')+' s · '+(end-begin+1)+' q';
  $('spec').textContent=clip.audio?'10 bits · PCM':'10 bits · mudo';
}
function enable(){
  for(const name of ['clip','modes','save'])$(name).disabled=recording||exporting;
  for(const name of ['seek','in','out','prev','next','reset'])$(name).disabled=recording;
  $('rec').disabled=exporting;
  $('rec').classList.toggle('on',recording);$('recLamp').hidden=!recording;
  $('rec').querySelector('span').textContent=recording?'Encerrar':'Gravar trecho';
}
function updateProfile(){
  $('gamut').textContent=profile()==='rwg'?'REDWideGamutRGB · experimental':clip.demo?'Padrão sintético · sem conversão':'BT.2020 presumido · curva original';
  render();
}
function chunk(n){
  const start=n-n%block;
  if(!cache.has(start)){
    const current=cache;
    current.set(start,api('frames/'+id+'/'+start,null,true).catch(e=>{current.delete(start);throw e;}));
    if(current.size>7)current.delete(current.keys().next().value);
  }
  return cache.get(start);
}
async function show(n){
  const ticket=++request;
  n=Math.min(clip.frames-1,Math.max(0,n));
  const data=await chunk(n);
  if(ticket!==request)return;
  pixels=new Uint16Array(data,(n%block)*N*3,N*1.5);
  frameNumber=n;
  if(recording){end=n;updateRange();}
  $('seek').value=n;$('now').textContent=tc(n);
  render();$('busy').hidden=true;
  const next=n-n%block+block;
  if(next<clip.frames)chunk(next).catch(()=>{});
}
async function choose(){
  pause();const ticket=++version;request++;pixels=null;cache=new Map();
  id=Number($('clip').value);clip=clips[id];begin=0;end=clip.frames-1;
  $('busy').hidden=false;$('code').textContent='';$('seek').max=end;
  $('source').textContent=clip.demo?'Original':'N-Log';
  $('model').textContent=clip.demo?'Demonstração':'Nikon Z50 II';
  $('format').textContent=clip.width+' × '+clip.height+'  ·  '+clip.fps.toFixed(2).replace('.',',')+'p  ·  10 bits';
  $('end').textContent=' / '+tc(clip.frames);$('fps').textContent='';
  $('result').hidden=true;audio.pause();audio.muted=true;icon($('sound'),'mute');
  if(audio.src)URL.revokeObjectURL(audio.src);
  audio.removeAttribute('src');audio.load();$('sound').disabled=true;
  if(clip.audio)api('sound/'+id,null,true).then(data=>{
    if(version!==ticket)return;
    audio.src=URL.createObjectURL(new Blob([data],{type:'audio/wav'}));$('sound').disabled=false;
  }).catch(()=>toast('Áudio da prévia indisponível.'));
  updateProfile();updateRange();enable();
  await show(0);
}
let timer=0;
function pause(){
  if(playing)request++;
  playing=false;audio.pause();cancelAnimationFrame(timer);icon($('play'),'play');
  $('play').setAttribute('aria-label','Reproduzir');
}
async function tick(){
  if(!playing)return;
  const elapsed=performance.now()-startTime;
  const target=Math.min(clip.frames-1,firstFrame+Math.floor(elapsed*clip.fps/1000));
  if(target!==frameNumber){
    try{await show(target);}catch(e){pause();recording=false;enable();toast(e.message);return;}
    if(!playing)return;
    shown++;
    if(performance.now()-lastTick>=1000){
      $('fps').textContent=(1000*shown/(performance.now()-lastTick)).toFixed(1).replace('.',',')+' fps no visor';
      lastTick=performance.now();shown=0;
    }
  }
  if(target===clip.frames-1&&elapsed>=(clip.frames-firstFrame)*1000/clip.fps){
    if(recording)finishRecord();else pause();
  }else timer=requestAnimationFrame(tick);
}
function listen(){
  if(!audio.muted&&audio.src){
    audio.currentTime=frameNumber/clip.fps;
    audio.play().catch(()=>{if(playing&&!audio.muted)toast('Prévia sem áudio.');});
  }
}
async function play(){
  if(!pixels||playing)return;
  if(frameNumber===clip.frames-1)await show(0);
  playing=true;firstFrame=frameNumber;startTime=lastTick=performance.now();shown=0;
  icon($('play'),'pause');$('play').setAttribute('aria-label','Pausar');
  listen();timer=requestAnimationFrame(tick);
}
function finishRecord(){
  pause();request++;recording=false;end=frameNumber;updateRange();enable();exportRange();
}
$('play').onclick=()=>recording?finishRecord():playing?pause():play();
$('rec').onclick=async()=>{
  if(recording){finishRecord();return;}
  if(!pixels||exporting)return;
  pause();
  if(frameNumber===clip.frames-1)await show(0);
  begin=end=frameNumber;recording=true;updateRange();enable();play();
};
$('sound').onclick=()=>{
  audio.muted=!audio.muted;icon($('sound'),audio.muted?'mute':'sound');
  if(audio.muted)audio.pause();else if(playing)listen();
};
function seek(n){if(!recording){pause();show(n).catch(e=>toast(e.message));}}
$('prev').onclick=()=>seek(frameNumber-1);
$('next').onclick=()=>seek(frameNumber+1);
$('seek').oninput=e=>seek(Number(e.target.value));
$('in').onclick=()=>{begin=frameNumber;if(end<begin)end=clip.frames-1;updateRange();};
$('out').onclick=()=>{end=frameNumber;if(begin>end)begin=0;updateRange();};
$('reset').onclick=()=>{begin=0;end=clip.frames-1;updateRange();};
$('clip').onchange=()=>{$('clip').blur();choose().catch(fail);};
$('modes').onchange=updateProfile;
$('pick').onclick=()=>$('import').click();
$('lut').onchange=()=>{$('lut').blur();$('exposureRow').hidden=$('lut').value!=='709';render();};
$('exposure').oninput=()=>{$('exposureValue').textContent=$('exposure').value+' EV';render();};
$('fc').onchange=render;
$('zebra').onchange=render;
$('cut').oninput=()=>{$('cutValue').textContent=$('cut').value+'%';render();};
$('import').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>20*1024*1024)throw Error('Limite de 20 MiB.');
    const next=readCube(await file.text());
    cube=next;
    if($('lut').options.length>2)$('lut').remove(2);
    $('lut').add(new Option(file.name,'custom'));$('lut').value='custom';$('lut').onchange();
    toast('LUT aplicada ao visor · '+cube.size+'³');
  }catch(err){toast(err.message);}
  e.target.value='';
};
$('stage').onpointermove=e=>{
  if(!pixels)return;
  const rect=$('view').getBoundingClientRect(),w=Math.min(rect.width,rect.height*W/H),h=w*H/W;
  const x=Math.floor((e.clientX-rect.left-(rect.width-w)/2)*W/w),y=Math.floor((e.clientY-rect.top-(rect.height-h)/2)*H/h);
  $('code').textContent=x>=0&&y>=0&&x<W&&y<H?'Y '+pixels[y*W+x]+' / 1023':'';
};
$('stage').onpointerleave=()=>{$('code').textContent='';};
$('keys').onclick=()=>$('help').showModal();
$('closeHelp').onclick=()=>$('help').close();
$('expand').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();
document.addEventListener('keydown',e=>{
  if(e.metaKey||e.ctrlKey||e.altKey||$('help').open||e.target.matches('select,input[type=file]'))return;
  if(e.target.matches('input[type=range]')&&e.key.startsWith('Arrow'))return;
  const name={' ':'play',arrowleft:'prev',arrowright:'next',i:'in',o:'out',r:'rec',f:'fc',z:'zebra',m:'sound'}[e.key.toLowerCase()];
  if(name&&clip&&pixels){e.preventDefault();if(!e.repeat||e.key.startsWith('Arrow'))$(name).click();}
});
async function exportRange(){
  if(exporting||!pixels)return;
  exporting=true;enable();$('result').hidden=true;
  try{
    await api('export',{clip:id,start:begin,stop:end+1,profile:profile()});
    await poll();
  }catch(err){exporting=false;enable();toast(err.message);}
}
function jobText(text){
  $('result').hidden=false;$('result').textContent=text;
}
async function poll(){
  const state=await api('job');
  exporting=state.status==='running';enable();
  $('progress').hidden=!exporting;$('save').hidden=exporting;
  if(exporting){
    $('progress').querySelector('progress').value=state.frame/state.total;
    jobText('Exportando · '+state.frame+' de '+state.total+' quadros');
    setTimeout(()=>poll().catch(fail),350);
  }else if(state.status==='done'){
    jobText('Última saída · '+state.frames+' quadros');
    const copy=document.createElement('button');copy.textContent='Copiar caminho';
    copy.onclick=async()=>{try{await navigator.clipboard.writeText(state.path);toast('Caminho copiado.');}catch{toast(state.path);}};
    const path=document.createElement('div');path.textContent=state.path.split('/').slice(-2).join('/');path.title=state.path;path.className='path';
    $('result').append(copy,path);
  }else if(state.status==='cancelled')jobText('Exportação cancelada.');
  else if(state.status==='error')jobText(state.message);
}
$('save').onclick=exportRange;
$('cancel').onclick=()=>api('cancel',{}).catch(fail);
function fail(e){pause();$('busy').hidden=false;$('busy').textContent=e.message;}
async function boot(){
  clips=await api('clips');
  clips.forEach((c,i)=>$('clip').add(new Option(c.name,String(i))));
  await choose();await poll();
}
boot().catch(fail);
