'use strict';
const $ = id => document.getElementById(id);
const defaults = {scene:1, profile:'red', lut:true, custom:false, falseColor:false,
  zebra:0, waveform:false, factor:1, guide:0, buffer:true, clean:false, evf:false};
const labels = {format:'Formato',profile:'Perfil de cor',space:'Espaço de cor',lut:'LUT do visor',
  falseColor:'False Color',zebra:'Zebra',waveform:'Waveform',buffer:'Buffer virtual',
  factor:'Desqueeze',guide:'Guias de quadro'};
const groups = {'Gravação':['format','profile','space'], 'Monitoramento':['lut','falseColor','zebra','waveform','buffer'],
  'Enquadramento':['factor','guide']};
const keys = Object.values(groups).flat();
const toggles = ['falseColor','waveform','buffer'];
const ratios = [1,1.33,1.5,1.8,2], guides = [0,16/9,1.85,2.39];
const profiles = {red:'RED Log3G10',nikon:'Nikon N-Log'};
const spaces = {red:'REDWideGamutRGB',nikon:'BT.2020'};
const views = {red:'RWG → 709*',nikon:'N-Log → 709*'};
const format = n => String(n).replace('.',',');
const value = k => ({
  format:'H.265 · 10 bits',profile:profiles[s.profile],space:spaces[s.profile],
  lut:!s.lut?'Desligada':s.custom?'Personalizada':views[s.profile],
  zebra:s.zebra?s.zebra+'%':'Desligada',factor:s.factor===1?'Desligado':format(s.factor)+'×',
  guide:!s.guide?'Desligadas':s.guide===16/9?'16:9':format(s.guide)+':1'
})[k] ?? (s[k]?'Ligado':'Desligado');
const image = $('image').getContext('2d',{willReadFrequently:true});
const wave = $('wave').getContext('2d');
const dialog = $('dialog');
let data, s = {...defaults}, cube, index = 0, selected = 0, timer, clock, version = 0;
let ready = false, persistent = true, preset;
const prefix = 'chart-demo-v1.';
function toast(message) {
  clearTimeout(timer);
  $('toast').textContent = message;
  $('toast').hidden = false;
  timer = setTimeout(()=>$('toast').hidden=true,3100);
}
function bytes(b64) {
  return Uint8Array.from(atob(b64), ch=>ch.charCodeAt(0));
}
function pack(table) {
  const u8 = new Uint8Array(table.values.buffer);
  let binary = '';
  for(let i=0;i<u8.length;i+=16384) binary+=String.fromCharCode(...u8.subarray(i,i+16384));
  return {size:table.size, codes:btoa(binary)};
}
function unpack(obj) {
  const values = new Uint16Array(bytes(obj.codes).buffer);
  if(!Number.isInteger(obj.size)||obj.size<2||obj.size>65||values.length!==3*obj.size**3)
    throw Error('Tabela inválida');
  return {...obj,values};
}
function restore(raw) {
  const obj = JSON.parse(raw);
  for(const [k,v] of Object.entries(defaults)){
    if(typeof obj.s[k]!==typeof v) throw Error('Ajuste incompleto');
  }
  const a = obj.s;
  if(![0,1].includes(a.scene)||!['red','nikon'].includes(a.profile)||!guides.includes(a.guide)
    ||!ratios.includes(a.factor)||!Number.isInteger(a.zebra)||a.zebra<0||a.zebra>100)
    throw Error('Ajuste inválido');
  cube = a.custom ? unpack(obj.cube) : undefined;
  s = {...a};
}
function save(slot='current') {
  const raw = JSON.stringify({s, cube:s.custom?{size:cube.size,codes:cube.codes}:null});
  if(slot==='preset') preset = raw;
  try {
    localStorage.setItem(prefix+slot, raw);
    persistent = true;
  } catch {persistent = false}
  $('storage').textContent = persistent?'Ajustes automáticos neste navegador.':'Armazenamento indisponível. Ajustes só nesta sessão.';
}
function parseCube(text) {
  let size, values, offset=0;
  for(const line of text.split(/\r?\n/)) {
    const row = line.split('#')[0].trim();
    if(!row||/^TITLE\s/.test(row)) continue;
    const [tag,...args] = row.split(/\s+/);
    if(tag==='LUT_3D_SIZE'&&!values) {
      size = Number(args[0]);
      if(args.length!==1||!Number.isInteger(size)||size<2||size>65) throw Error('Use uma LUT 3D de 2 a 65 pontos por eixo.');
      values = new Uint16Array(3*size**3);
    } else if(['DOMAIN_MIN','DOMAIN_MAX'].includes(tag)) {
      if(args.length!==3||args.some(x=>+x!==(tag==='DOMAIN_MIN'?0:1))) throw Error('Domínio da LUT deve ser de 0 a 1.');
    } else {
      if(!values||args.length!==2||offset>=values.length) throw Error('Formato .cube inválido.');
      for(const v of [tag,...args]) {
        if(!Number.isFinite(+v)) throw Error('Amostra inválida.');
        values[offset++] = Math.round(65535*Math.min(1,Math.max(0,+v)));
      }
    }
  }
  if(!values||offset!==values.length) throw Error('LUT 3D incompleta.');
  return {...pack({size,values}), values};
}
// Trilinear preview, red is the fastest changing coordinate in a .cube file.
function applyCube(pixels, table) {
  const {size:n,values:v} = table, d = (n-1)/255, g = 3*n, b = 3*n*n;
  for(let i=0;i<pixels.length;i+=4){
    const r0=pixels[i]*d, g0=pixels[i+1]*d, b0=pixels[i+2]*d;
    const x=Math.min(n-2,r0|0), y=Math.min(n-2,g0|0), z=Math.min(n-2,b0|0);
    const u=r0-x, t=g0-y, w=b0-z;
    for(let c=0;c<3;c++){
      const p=3*x+g*y+b*z+c, q=p+b;
      pixels[i+c]=((1-w)*((1-t)*((1-u)*v[p]+u*v[p+3])+t*((1-u)*v[p+g]+u*v[p+g+3]))
        +w*((1-t)*((1-u)*v[q]+u*v[q+3])+t*((1-u)*v[q+g]+u*v[q+g+3])))/257;
    }
  }
}
function waveform(y){
  const points = wave.createImageData(320,132), p = points.data;
  for(let i=0;i<p.length;i+=4) p[i+3]=208;
  for(let i=0;i<y.length;i++){
    const j=4*((i%640>>1)+320*(129-(y[i]>>3)));
    p[j]+=32;p[j+1]+=76;p[j+2]+=48;p[j+3]=255;
  }
  wave.putImageData(points,0,0);
  wave.fillStyle='#ffffff5c';
  for(let i=2;i<=130;i+=32) wave.fillRect(0,i,320,1);
}
function layoutGuide(){
  const ratio=16/9*s.factor;
  $('image').style.transform='scaleY('+(1/s.factor)+')';
  $('guide').hidden=!s.guide;
  $('guide').style.width=(100*Math.min(1,s.guide/ratio))+'%';
  $('guide').style.height=(100/s.factor*Math.min(1,ratio/s.guide))+'%';
}
let palette, submenu;
async function draw(){
  if(!data) return;
  const ticket=++version, clip=data.clips[s.scene], i=index;
  const layer=s.profile+(s.lut&&!s.custom?'709':'');
  try{
    const {y,frame}=chartFrame(s.scene,i,layer);
    if(ticket!==version) return;

    const colors=new Uint32Array(frame.data.buffer);
    if(s.lut&&s.custom&&!s.falseColor) applyCube(frame.data,cube);
    const level=s.zebra?Math.round(s.zebra*1023/100):921;
    let count=0;
    for(let j=0;j<y.length;j++){
      if(s.falseColor) colors[j]=palette[y[j]];
      if(y[j]>=level){
        count++;
        if(s.zebra&&((j%640+(j/640|0))%12)<6) colors[j]=0xff101010;
      }
    }
    image.putImageData(frame,0,0);
    if(s.waveform) waveform(y);
    $('wave').hidden=!s.waveform;
    $('scale').hidden=!s.falseColor;
    $('reticle').hidden=s.falseColor;
    $('profile').textContent=s.profile==='red'?'Log3G10':'N-Log';
    $('mode').textContent=s.falseColor?'FALSE COLOR':s.lut?value('lut'):'LOG';
    $('buffer').textContent=s.buffer?'SIM '+(1+Math.floor(i/10))+'/3':'';
    $('alerts').textContent='Y≥'+level+' '+format((100*count/y.length).toFixed(2))+'%';
    $('time').textContent='Q '+String(clip.start+i*data.step).padStart(4,'0');
    $('seek').value=i;
    layoutGuide();
    $('notice').hidden=true;
    ready=true;
    $('image').dataset.frame=[clip.name,i,layer].join('/');
  }catch{
    if(ticket!==version) return;
    pause();
    $('notice').hidden=false;
    $('notice').textContent='Falha ao ler a prévia. Tente outro padrão ou reabra a página em um navegador recente.';
  }
}
function pause(){
  clearInterval(clock);clock=null;
  $('play').setAttribute('aria-label','Reproduzir');
  $('play').querySelector('use').setAttribute('href','#start');
}
function move(delta){
  if(!ready) return;
  const n=data.frames;
  index=(index+delta+n)%n;
  draw();
}
function play(){
  if(clock) return pause();
  if(!ready) return;
  $('play').setAttribute('aria-label','Pausar');
  $('play').querySelector('use').setAttribute('href','#stop');
  clock=setInterval(()=>move(1),1000/15);
}
function quick(){
  const box=$('quick');
  if(box.hidden) return;
  if(submenu){
    const {title,choices,position}=submenu;
    box.innerHTML='<h3>'+title+'</h3>';
    choices.forEach(([name,action,active,reason],i)=>{
      const btn=document.createElement('button');
      btn.textContent=name;
      const status=document.createElement('span');
      status.textContent=reason||(active?'✓':'');
      btn.append(status);
      btn.disabled=!action;
      if(position===i) btn.className='current';
      btn.onclick=()=>{submenu=null;action();quick()};
      box.append(btn);
    });
    box.insertAdjacentHTML('beforeend','<small>▲ ▼ Selecionar　 OK Aplicar　 ◀ Voltar</small>');
    return;
  }
  const start=Math.min(Math.max(selected-3,0),keys.length-7);
  box.innerHTML='<h3>Cinema Tools</h3>';
  keys.slice(start,start+7).forEach((k,i)=>{
    const btn=document.createElement('button');
    btn.innerHTML='<span>'+labels[k]+'</span><span>'+value(k)+'</span>';
    if(start+i===selected) btn.className='current';
    btn.onclick=()=>{selected=start+i;edit(k)};
    box.append(btn);
  });
  box.insertAdjacentHTML('beforeend','<small>▲ ▼ Selecionar　 OK Ajustar　 ◀ Voltar　　 '+(selected+1)+' / '+keys.length+'</small>');
}
function menu(){
  submenu=null;
  $('quick').hidden=!$('quick').hidden;
  if(!$('quick').hidden) pause();
  $('info').setAttribute('aria-pressed',String(!$('quick').hidden));
  quick();
}
function update(changes={}){
  if(changes.scene!==undefined&&s.scene!==changes.scene) {index=0;pause()}
  Object.assign(s,changes);
  document.body.classList.toggle('ev',s.evf);
  $('monitor').classList.toggle('clean',s.clean);
  $('scene').value=s.scene;
  for(const [id,on] of Object.entries({lcd:!s.evf,evf:s.evf,fn1:s.falseColor,fn2:s.lut,info:!$('quick').hidden})){
    $(id).setAttribute('aria-pressed',String(on));
  }
  for(const k of keys){
    const row=$('row-'+k);
    if(toggles.includes(k)) row.setAttribute('aria-pressed',String(s[k]));
    else row.querySelector('em span').textContent=value(k);
  }
  save();quick();draw();
}
function showChoices(title, choices, note){
  pause();
  if(!$('quick').hidden&&Object.values(labels).includes(title)){
    submenu={title,choices,position:Math.max(0,choices.findIndex(x=>x[2]))};
    quick();
    return;
  }
  $('title').textContent=title;
  const details=$('details');
  details.replaceChildren();
  for(const [name,action,active,reason] of choices){
    const btn=document.createElement('button');
    btn.className='choice';
    btn.textContent=name;
    btn.disabled=!action;
    if(reason){
      const em=document.createElement('em');em.textContent=reason;btn.append(em);
    }
    if(active!==undefined) btn.setAttribute('aria-pressed',String(active));
    btn.onclick=()=>{dialog.close();action()};
    details.append(btn);
  }
  if(note){
    const p=document.createElement('p');p.textContent=note;details.append(p);
  }
  dialog.showModal();
  (details.querySelector('[aria-pressed=true]')||details.querySelector('button:enabled'))?.focus();
}
function edit(k){
  if(toggles.includes(k)) return update({[k]:!s[k],clean:false});
  if(k==='format') return showChoices(labels[k],[
    [value(k),()=>{},true],...['Apple ProRes','N-RAW','RED RAW'].map(n=>[n,null,false,'Indisponível'])
  ],'H.265 é a referência dos testes em computador. Esta demonstração gera padrões no navegador e não grava arquivos.');
  if(k==='profile'||k==='space'){
    return showChoices(labels[k],['red','nikon'].map(p=>[(k==='profile'?profiles:spaces)[p],
      ()=>update({profile:p,custom:false}),s.profile===p]),
    'Perfil e espaço mudam juntos. A simulação associa Nikon N-Log a BT.2020 e RED Log3G10 a REDWideGamutRGB. Mudar de perfil volta à LUT correspondente.');
  }
  if(k==='lut') return showChoices(labels[k],[
    ['Desligada',()=>update({lut:false}),!s.lut],
    ...['red','nikon'].map(p=>[views[p],()=>update({lut:true,profile:p,custom:false}),s.lut&&!s.custom&&s.profile===p]),
    ...(cube?[['Personalizada',()=>update({lut:true,custom:true}),s.lut&&s.custom]]:[]),
    ['Carregar .cube…',()=>$('file').click()]
  ],'A LUT integrada seleciona seu perfil. *As duas prévias usam curvas ilustrativas. A LUT personalizada recebe o Log atual sem ganho. False Color cobre a prévia.');
  if(k==='zebra'){
    showChoices(labels[k],[['Desligada',()=>update({zebra:0}),!s.zebra],
      ...[70,90,95,100].map(n=>[n+'%',()=>update({zebra:n}),s.zebra===n])],
      'Limite em porcentagem do código Y10 de faixa completa, antes da LUT. O visor usa a luminância sintética de cada ponto.');
    if(submenu){
      submenu.choices.push(['Personalizar…',()=>{menu();edit('zebra')}]);
      quick();
      return;
    }
    $('details').insertAdjacentHTML('beforeend','<p><label>Personalizar　<output id="percent"></output><input type="range" min="1" max="100" id="limit" style="width:100%;height:34px"></label><button class="choice" id="apply">Aplicar limite</button></p>');
    $('limit').value=s.zebra||90;
    $('limit').oninput=()=>$('percent').textContent=$('limit').value+'%';
    $('limit').oninput();
    $('apply').onclick=()=>{dialog.close();update({zebra:+$('limit').value})};
    return;
  }
  showChoices(labels[k],(k==='factor'?ratios:guides).map(n=>[
    k==='factor'?(n===1?'Desligado':format(n)+'×'):(!n?'Desligadas':n===16/9?'16:9':format(n)+':1'),
    ()=>update({[k]:n}),s[k]===n]));
}
function direction(key){
  if($('quick').hidden){
    if(['ArrowLeft','ArrowRight'].includes(key)){pause();move(key==='ArrowLeft'?-1:1)}
    else menu();
  } else if(submenu){
    if(key==='ArrowLeft') submenu=null;
    else if(key==='ArrowRight'||key==='Enter'){
      const action=submenu.choices[submenu.position][1];
      submenu=null;
      action();
    }else{
      const n=submenu.choices.length;
      do{
        submenu.position=(submenu.position+(key==='ArrowUp'?-1:1)+n)%n;
      }while(!submenu.choices[submenu.position][1]);
    }
    quick();
  } else if(key==='ArrowLeft') menu();
  else if(['ArrowRight','Enter'].includes(key)) edit(keys[selected]);
  else {selected=(selected+(key==='ArrowUp'?-1:1)+keys.length)%keys.length;quick()}
}
function help(){
  showChoices('Atalhos e visor',[], '1  ·  Fn1 alterna False Color\n2  ·  Fn2 alterna a LUT\nD  ·  DISP alterna forma de onda, tela limpa e dados\nI ou M  ·  Menu no visor\nSetas e Enter  ·  Navegar e confirmar\nEsc  ·  Voltar\nV  ·  LCD ou EVF\nEspaço  ·  Reproduzir ou pausar\n← e →  ·  Amostra anterior ou seguinte\n\nBarras e rampa são geradas localmente a 15 fps nominais. O indicador SIM é ilustrativo. A medição de exposição usa a entrada sintética anterior às curvas. Não há firmware, câmera ou QEMU em execução nesta página.');
  $('details').lastChild.style.whiteSpace='pre-line';
}
for(const [heading,ks] of Object.entries(groups)){
  $('rows').insertAdjacentHTML('beforeend','<h3>'+heading+'</h3>');
  for(const k of ks){
    const btn=document.createElement('button');
    btn.id='row-'+k;btn.className='row';
    btn.innerHTML='<span>'+labels[k]+'</span>'+(toggles.includes(k)?'<i class="switch"></i>':'<em><span></span><svg><use href="#down"/></svg></em>');
    btn.onclick=()=>{if(!$('quick').hidden) menu();edit(k)};
    $('rows').append(btn);
  }
}
$('savePreset').onclick=()=>{save('preset');toast(persistent?'Ajuste salvo neste navegador':'Ajuste salvo só nesta sessão')};
$('restore').onclick=()=>showChoices('Restaurar',[
  ['Último ajuste salvo',preset?()=>{try{restore(preset);pause();index=0;update();toast('Ajuste restaurado')}catch{toast('Ajuste salvo inválido')}}:null,undefined,preset?'':'Nenhum salvo'],
  ['Padrão do simulador',()=>{cube=null;update(defaults);toast('Padrão restaurado')}]
],'O ajuste salvo continua disponível ao voltar ao padrão.');
$('file').onchange=async()=>{
  const file=$('file').files[0];$('file').value='';
  if(!file) return;
  try{
    if(file.size>20*1024*1024) throw Error('Limite de 20 MB.');
    cube=parseCube(await file.text());
    update({lut:true,custom:true});toast('LUT carregada no visor');
  }catch(e){toast(e.message+' Tente outra LUT.')}
};
$('scene').onchange=()=>update({scene:+$('scene').value});
$('seek').oninput=()=>{pause();index=+$('seek').value;draw()};
$('play').onclick=$('playKey').onclick=play;
$('prevFrame').onclick=()=>{pause();move(-1)};
$('nextFrame').onclick=()=>{pause();move(1)};
$('fn1').onclick=()=>edit('falseColor');
$('fn2').onclick=()=>update({lut:!s.lut,clean:false});
$('info').onclick=$('menu').onclick=menu;
$('disp').onclick=()=>update(s.clean?{clean:false}:s.waveform?{waveform:false,clean:true}:{waveform:true});
$('finder').onclick=$('evf').onclick=()=>update({evf:true});
$('lcd').onclick=()=>update({evf:false});
$('help').onclick=help;
for(const id of ['fn1','fn2','disp','play','playKey','evf','lcd','finder','restore']){
  $(id).addEventListener('click',()=>{if(!$('quick').hidden) menu()},true);
}
for(const b of document.querySelectorAll('[data-key]')) b.onclick=()=>direction(b.dataset.key);
dialog.onclick=e=>{
  const r=dialog.getBoundingClientRect();
  if(e.target===dialog&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)) dialog.close();
};
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,select')) return;
  const k=e.key;
  if(dialog.open){
    if(k==='ArrowUp'||k==='ArrowDown'){
      const list=Array.from(dialog.querySelectorAll('.choice:enabled'));
      if(list.length){e.preventDefault();list[(list.indexOf(document.activeElement)+(k==='ArrowUp'?-1:1)+list.length)%list.length].focus()}
    }
    return;
  }
  if(k==='Escape'){
    if(!$('quick').hidden) direction('ArrowLeft');else if(s.evf) update({evf:false});
    return;
  }
  if(k.startsWith('Arrow')||k==='Enter'){
    if(k==='Enter'&&e.target.matches('button')&&($('quick').hidden||e.target.matches('#quick button'))) return;
    e.preventDefault();direction(k);return;
  }
  if(k===' '&&e.target.matches('button:focus-visible')&&!e.target.matches('#play,#playKey')) return;
  const action={'1':'fn1','2':'fn2','i':'info','m':'menu','d':'disp','v':s.evf?'lcd':'evf',' ':'play','?':'help'}[k.toLowerCase()];
  if(action){e.preventDefault();$(action).click()}
});
try{
  const raw=localStorage.getItem(prefix+'current');
  preset=localStorage.getItem(prefix+'preset');
  if(raw) restore(raw);
}catch{toast('Ajustes locais indisponíveis. Usando o padrão.')}
try{
  $('notice').textContent='Preparando o visor…';
  data=chartData;
  palette=new Uint32Array(1024);
  for(const [low,hex] of data.zones){
    const rgb=hex.slice(1).match(/../g).map(v=>parseInt(v,16));
    palette.fill(new Uint32Array(new Uint8Array([...rgb,255]).buffer)[0],low);
    const mark=document.createElement('span');
    mark.style.borderColor=hex;mark.textContent=low;$('scale').prepend(mark);
  }
  $('seek').max=data.frames-1;
  update();
}catch{
  data=null;
  $('notice').textContent='Mantenha charts.js e app.js na pasta do simulador.';
}
