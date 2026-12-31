'use strict';
/* Los móviles antiguos traen un navegador interno de antes de 2020: esto es de Chrome 86. */
if(!Element.prototype.replaceChildren)Element.prototype.replaceChildren=function(...v){while(this.firstChild)this.firstChild.remove();this.append(...v)};
const $=s=>document.querySelector(s),panel=$('#vista-panel'),AS=$('#asistente');
let arranque=0,E=null,actual=0,cargado=false,firmaL='',firmaM='',qrPuesto=false,filtro='';
const LOC={en:'en-GB'}[LENGUA]||LENGUA||'es',L=(s,d)=>{s=TEXTOS[s]||s;return d?s.replace(/\{(\w+)\}/g,(m,k)=>k in d?d[k]:m):s};
/* El HTML está en español: aquí se traduce, antes de enseñarlo. */
document.documentElement.lang=LENGUA||'es';
{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(w.nextNode()){const n=w.currentNode,x=n.data.trim();if(TEXTOS[x])n.data=n.data.replace(x,()=>TEXTOS[x])}
 for(const n of document.querySelectorAll('[aria-label],[title],[placeholder],[alt]'))for(const a of['aria-label','title','placeholder','alt']){const x=n.getAttribute(a);if(x&&TEXTOS[x])n.setAttribute(a,TEXTOS[x])}}
const recordar=(k,v)=>{try{if(v===undefined)return localStorage.getItem('ch9-'+k);localStorage.setItem('ch9-'+k,v)}catch{return null}};
const el=(t,c,x)=>{const n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n};
async function pedir(u,d){const r=await fetch(u,d===undefined?{}:{method:'POST',headers:{'X-CH9':'1','Content-Type':'application/json'},body:JSON.stringify(d)});const j=await r.json();if(!r.ok)throw Error(j.error);return j}
let reloj;function decir(t){const a=$('#aviso');($('dialog[open]')||document.body).append(a);a.textContent=t;a.hidden=false;clearTimeout(reloj);reloj=setTimeout(()=>a.hidden=true,5000)}
function pulsar(b,fn){b=typeof b=='string'?$(b):b;b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){decir(e.message)}finally{b.disabled=false}};return b}
const plano=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();

/* Preguntas: OK o Cancelar. Con campo, devuelve lo escrito. */
function preguntar({titulo,texto='',ok='OK',peligro=false,campo,nota='',minimo=0}){const d=$('#pregunta'),f=$('#p-frase');$('#p-titulo').textContent=titulo;$('#p-texto').textContent=texto;$('#p-texto').hidden=!texto;$('#p-si').textContent=ok;$('#p-si').className='p'+(peligro?' peligro':'');
 $('#p-campo').hidden=!campo;f.previousElementSibling.textContent=campo||'';$('#p-nota').textContent=nota;f.value='';d.returnValue='no';
 d.querySelector('form').onsubmit=e=>{if(e.submitter?.id!='p-no'&&campo&&f.value&&f.value.length<minimo){e.preventDefault();$('#p-nota').textContent=L('Usa al menos {n} caracteres, o déjalo vacío.',{n:minimo})}};
 f.onkeydown=e=>{if(e.key=='Enter'){e.preventDefault();$('#p-si').click()}};
 return new Promise(r=>{d.onclose=()=>{const v=d.returnValue=='si'&&(campo?{frase:f.value}:true);f.value='';r(v)};d.showModal();(campo?f:$(peligro?'#p-no':'#p-si')).focus()})}
async function subir(u,b){const r=await fetch(u,{method:'POST',headers:{'X-CH9':'1'},body:b});const j=await r.json();if(!r.ok)throw Error(j.error);return j}

/* Aspecto */
const sistema=matchMedia('(prefers-color-scheme:dark)');let fondo='',mia=0;
function tema(){const t=recordar('tema')||'';document.documentElement.dataset.tema=t;document.querySelectorAll('.cambia-tema').forEach(x=>x.checked=t?t=='oscuro':sistema.matches)}
document.querySelectorAll('.cambia-tema').forEach(x=>x.onchange=()=>{recordar('tema',x.checked?'oscuro':'claro');tema()});sistema.onchange=tema;tema();
function ponerFondo(f,otra){if(f==fondo&&!otra)return;fondo=f;$('#fondo').className=f;document.querySelectorAll('[name=fondo]').forEach(r=>r.checked=r.value==f);if(E?.fondo_propio||otra){mia=Date.now();const u='/api/fondo?v='+mia;document.documentElement.style.setProperty('--mia',`url(${u})`)}}
document.querySelectorAll('[name=fondo]').forEach(r=>r.onchange=async()=>{if(r.value=='imagen'&&!mia){document.querySelectorAll('[name=fondo]').forEach(x=>x.checked=x.value==fondo);return $('#fichero-fondo').click()}try{await pedir('/api/config',{fondo:r.value});ponerFondo(r.value)}catch(e){decir(e.message)}});
$('#elegir-fondo').onclick=()=>$('#fichero-fondo').click();
$('#fichero-fondo').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;try{let b;try{b=await createImageBitmap(f)}catch{throw Error(L('No puedo abrir esa imagen. Prueba con JPEG o PNG'))}
 const k=Math.min(1,2560/Math.max(b.width,b.height)),c=document.createElement('canvas');c.width=Math.max(1,b.width*k);c.height=Math.max(1,b.height*k);const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.drawImage(b,0,0,c.width,c.height);
 await subir('/api/fondo',await new Promise(r=>c.toBlob(r,'image/jpeg',.88)));ponerFondo('imagen',true);decir(L('Fondo cambiado'))}catch(x){decir(x.message)}};

/* Estado */
const pos=db=>Math.max(0,Math.min(100,(db+90)/90*100));
const juicio=e=>!e.activa?['',L('Sin sonido')]:e.pico>-2?['alto',L('Demasiado alto: se distorsiona')]:e.nivel<E.ajustes.umbral_db?['bajo',L('En silencio')]:e.nivel<-38?['bajo',L('Muy bajo')]:['',L('Correcto')];
const historia=[],lienzo=$('#historia');
function dibujar(){const g=lienzo.getContext('2d'),w=lienzo.width=lienzo.clientWidth*devicePixelRatio,h=lienzo.height=76*devicePixelRatio,n=Math.floor(lienzo.clientWidth/4);while(historia.length>n)historia.shift();const a=w/n;
 historia.forEach((x,i)=>{const y=x[0]/100*h;g.fillStyle=x[1]=='tx'?'#ff9a8c':x[1]?'#8cc8ff':'#2b5f95';g.fillRect((n-historia.length+i)*a,h-y,a*.7,y)});g.fillStyle='#e6f0fb99';g.fillRect(0,h-pos(E.ajustes.umbral_db)/100*h,w,devicePixelRatio)}
async function estado(){try{E=await pedir('/api/estado')}catch{$('#estado').textContent=L('CH9 no responde. ¿Está cerrado?');$('#luz').className='mal';return}
 const s=E.escucha,v=E.avisos,m=E.modelos,tx=E.emision.activa;if(!cargado){cargado=true;if(window.App)console.log('CH9 lista');await rellenar();if(!E.ajustes.asistente_hecho)abrirAsistente()}
 if(arranque&&arranque!=E.arranque)return location.reload();arranque=E.arranque;ponerFondo(E.ajustes.fondo);$('#nombre').textContent=E.ajustes.estacion;document.title='CH9 · '+L('Canal {canal}',{canal:E.ajustes.canal});
 document.querySelectorAll('.cable').forEach(verCable);if(E.movil){const x=E.cable;$('#oye-por').textContent=L('Ahora oye por: {nombre}',{nombre:x.oye||'—'});$('#sale-por').textContent=L('Ahora transmite por: {nombre}',{nombre:x.sale||'—'});$('#teclas').hidden=!x.teclas;$('#teclas').textContent=L('El cable ha «pulsado» solo el volumen {n} veces. CH9 no le hace caso.',{n:x.teclas})}const mal=E.emision.peligro?E.emision.peligro:s.error?L('Sin sonido: {error}',{error:s.error}):E.movil&&!E.cable.entrada&&!E.ajustes.dispositivo.endsWith('[móvil]')?L('El móvil no detecta el cable: escucha por su propio micrófono'):!m.listo_oir?L('Graba, pero falta el modelo para transcribir'):v.error||(!v.destino?L('A la escucha, sin contacto al que avisar'):'');
 $('#estado').textContent=tx?L('Emitiendo…'):s.grabando?L('Recibiendo un mensaje…'):mal||(s.activa?L('Canal libre'):L('Abriendo el sonido…'))+(E.sin_transcribir?' · '+L('{n} sin transcribir',{n:E.sin_transcribir}):'')+(E.avisos_por_enviar?' · '+L('{n} avisos en cola',{n:E.avisos_por_enviar}):'');
 $('#luz').className=tx||s.grabando?'uso':mal?'mal':'';$('#al-aire').hidden=!tx;
 historia.push([pos(s.nivel),tx?'tx':s.grabando]);dibujar();const[c,t]=juicio(s);
 document.querySelectorAll('.medidor').forEach(x=>{x.querySelector('.nivel').style.width=pos(s.nivel)+'%';x.querySelector('.nivel').className='nivel '+c;x.querySelector('.umbral').style.left=pos(E.ajustes.umbral_db)+'%'});
 document.querySelectorAll('.lectura').forEach(x=>x.textContent=s.activa?`${s.nivel} dB: ${t}`:s.error);
 for(const fr of document.querySelectorAll('.franja')){fr.hidden=!(m.faltan.length||m.error);fr.firstElementChild.textContent=m.bajando?L('Descargando: {que}… {p}',{que:m.bajando.replace(/ \(.*/,''),p:m.progreso<95?m.progreso+' %':L('descomprimiendo')}):m.error||L('Faltan por descargar: {que} ({megas} MB). Después funciona sin internet.',{que:m.faltan.map(x=>x.replace(/ \((?!UK).*/,'')).join(' + '),megas:m.megas});fr.lastElementChild.hidden=!!m.bajando}
 const d=$('#t-destino');d.className=v.error?'err':v.destino?'ok':'';d.textContent=v.error||(v.destino?L('Vinculado con {quien}',{quien:v.destino}):v.qr?L('Escanéalo con Delta Chat en el móvil. No lo enseñes a nadie más: quien lo escanee primero recibirá las alertas y podrá hablar por la radio.'):v.vinculando?L('Preparando la cuenta…'):L('Todavía no hay contacto.'));
 $('#vincular').hidden=!!v.destino||v.vinculando;$('#vincular').disabled=!v.listo;$('#prueba').hidden=$('#quitar').hidden=!v.destino;$('#cancelar').hidden=!v.qr;
 if(v.qr!=qrPuesto){qrPuesto=v.qr;$('#qr').hidden=!v.qr;if(v.qr)$('#qr').src='/api/qr.svg?'+Date.now()}
 $('#t-voz').textContent=m.listo_hablar?L('Se leerá en voz alta: {idioma}. Cualquiera en el canal puede oírlo.',{idioma:m.idiomas[E.ajustes.idioma]}):E.movil?L('Falta la voz de este idioma: instálala en el panel de control, en Voces del móvil.'):L('Falta la voz sintética: descárgala para emitir texto.');
 if(AS.open)vigilar()}

/* Idioma */
async function ponerLengua(x){await pedir('/api/config',{lengua:x});location.reload()}
function banderas(){return Object.entries(IDIOMAS).map(([k,n])=>{const b=el('button',k==(LENGUA||'es')?'actual':''),i=el('img');b.type='button';b.lang=k;b.title=n;b.setAttribute('aria-pressed',k==(LENGUA||'es'));i.src=`/banderas/${k}.svg`;i.alt='';b.append(i,el('span','',n));b.onclick=()=>ponerLengua(k).catch(e=>decir(e.message));return b})}
document.querySelector('.banderas').append(...banderas());

/* Emitir una prueba y esperar a que acabe */
async function emitir(tipo){await pedir('/api/emision',{tipo});await new Promise(r=>setTimeout(r,700));await estado();while(E.emision.activa){await new Promise(r=>setTimeout(r,200));await estado()}if(E.emision.peligro||E.emision.error)throw Error(E.emision.peligro||E.emision.error)}

/* Panel */
async function rellenar(){const a=E.ajustes,m=E.modelos;for(const[k,v]of Object.entries(m.idiomas))$('#idioma').add(new Option(v,k));for(const[k,v]of Object.entries(m.opciones))$('#modelo').add(new Option(v,k));await sonidos();volcar(a)}
async function sonidos(otra){let d={entradas:[],salidas:[]};try{d=await pedir('/api/dispositivos'+(otra?'?buscar=1':''))}catch{}
 for(const[id,l]of[['dispositivo',d.entradas],['salida',d.salidas]]){const s=$('#'+id),v=E.ajustes[id];s.length=1;if(E.movil)s.options[0].text=L('Automático: el cable o el USB conectado');l.forEach(x=>s.add(new Option(x,x)));if(v&&!l.includes(v))s.add(new Option(L('{nombre} (desconectada)',{nombre:v}),v));s.value=v}
 const s=$('#ptt_puerto'),v=E.ajustes.ptt_puerto,l=d.puertos||[];s.length=1;l.forEach(x=>s.add(new Option(x.nombre,x.puerto)));if(v&&!l.some(x=>x.puerto==v))s.add(new Option(L('{nombre} (desconectada)',{nombre:v}),v));s.value=v}
function volcar(a){for(const x of panel.elements)if(x.name&&x.type!='radio'&&x.name in a){if(x.type=='checkbox')x.checked=a[x.name];else x.value=x.name=='palabras'?a.palabras.join(', '):a[x.name]}}
const porCable=()=>E.ajustes.ptt!='vox';
function verPtt(){const p=E&&E.movil?'vox':$('#ptt').value;document.querySelectorAll('[data-ptt]').forEach(x=>x.hidden=!x.dataset.ptt.split(' ').includes(p));document.querySelectorAll('[data-movil]').forEach(x=>x.hidden=!E?.movil);document.querySelectorAll('[data-pc]').forEach(x=>x.hidden=!!E?.movil)}
$('#ptt').onchange=()=>{if($('#ptt').value!='vox'&&+$('#vox_tono_ms').value==500)$('#vox_tono_ms').value=100;verPtt()};
pulsar('#buscar-d',async()=>{const v={};for(const k of['dispositivo','salida','ptt_puerto'])v[k]=$('#'+k).value;await sonidos(true);for(const k in v)$('#'+k).value=v[k]});
const usarPtt=()=>pedir('/api/config',{ptt:$('#ptt').value,ptt_puerto:$('#ptt_puerto').value,ptt_linea:$('#ptt_linea').value,rigctld:$('#rigctld').value});
pulsar('#probar-ptt',async()=>{await usarPtt();await emitir('ptt')});
/* La app de Android ofrece «App»; en un navegador no existe. */
if(window.App){$('#m-arranque').checked=App.arranque();$('#m-arranque').onchange=e=>App.ponArranque(e.target.checked);$('#m-bateria').onclick=()=>App.bateria();$('#m-voces').onclick=()=>App.voces()}
function verPanel(si){$('#vista-lista').hidden=si;panel.hidden=!si;if(si&&E){volcar(E.ajustes);verPtt();sonidos().then(()=>volcar(E.ajustes))}}
$('#abrir-panel').onclick=()=>verPanel(true);$('#cerrar-panel').onclick=()=>verPanel(false);
panel.onsubmit=async e=>{e.preventDefault();const d={};for(const x of panel.elements)if(x.name&&x.name!='fondo')d[x.name]=x.type=='checkbox'?x.checked:x.value;try{await pedir('/api/config',d);decir(L('Ajustes guardados'));verPanel(false);estado()}catch(x){decir(x.message)}};
document.querySelectorAll('.franja .p').forEach(b=>pulsar(b,()=>pedir('/api/modelo',{})));pulsar('#vincular',()=>pedir('/api/vincular',{}));pulsar('#cancelar',()=>pedir('/api/desvincular',{}));
pulsar('#prueba',async()=>{await pedir('/api/prueba',{});decir(L('Prueba enviada a Delta Chat'))});
pulsar('#quitar',async()=>{if(await preguntar({titulo:L('¿Cambiar de contacto?'),texto:L('El actual dejará de recibir alertas y de poder responder.')}))await pedir('/api/desvincular',{})});
pulsar('#exportar',async()=>{const id=!!E.avisos.destino,r=await preguntar({titulo:L('Exportar CH9'),ok:L('Exportar'),texto:L('Las conversaciones y los audios van sin cifrar dentro del .zip: guárdalo en un sitio seguro.'),...(id?{campo:L('Frase para proteger la identidad'),minimo:12,nota:L('Mínimo 12 caracteres. La necesitarás para recuperar Delta Chat. Si la dejas vacía, la identidad no se incluye.')}:{})});if(!r)return;
 decir(L('Preparando el .zip…'));const x=await pedir('/api/exportar',{frase:r.frase||''}),a=el('a');a.href='/api/exportar/'+x.fichero;a.download=x.fichero;a.click();decir(L('Listo: {fichero}',{fichero:x.fichero}))});
$('#importar').onclick=()=>$('#fichero-zip').click();
$('#fichero-zip').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;const b=$('#importar');b.disabled=true;try{decir(L('Comprobando el .zip…'));const i=await subir('/api/importar/subir',f);
 const r=await preguntar({titulo:L('¿Cargar esta copia?'),ok:L('Cargar'),peligro:true,texto:L('Fecha: {fecha}. Audios: {n}.',{fecha:new Date(i.fecha*1e3).toLocaleString(LOC,{dateStyle:'long',timeStyle:'short'}),n:i.audios})+'\n\n'+L('Sustituye las conversaciones y los ajustes actuales, y CH9 se reinicia. Lo de ahora queda guardado en la carpeta «anterior».'),...(i.identidad?{campo:L('Frase de la identidad'),nota:L('Si la dejas vacía, se conserva el contacto de Delta Chat que haya ahora. No uses la misma identidad en dos equipos a la vez.')}:{})});if(!r)return;
 decir(L('Cargando… CH9 se reiniciará solo.'));await pedir('/api/importar',{frase:r.frase||''})}catch(x){decir(x.message)}finally{b.disabled=false}};
pulsar('#apagar',async()=>{if(await preguntar({titulo:L('¿Apagar CH9?'),texto:L('Se dejará de vigilar el canal {canal}.',{canal:E.ajustes.canal}),peligro:true})){await pedir('/api/apagar',{});decir(L('CH9 apagado'))}});
pulsar('#parar',()=>pedir('/api/parar',{}));

/* Conversaciones */
const DIA=864e5,hoy=()=>new Date().setHours(0,0,0,0);
const cuando=s=>{const d=new Date(s*1e3),x=hoy();return d>=x?d.toLocaleTimeString(LOC,{hour:'2-digit',minute:'2-digit'}):d>=x-DIA?L('Ayer'):d.toLocaleDateString(LOC,{day:'numeric',month:'short'})};
const dibujo=(a)=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(s.namespaceURI,'path');s.setAttribute('viewBox','0 0 24 24');p.setAttribute('d',a?'M12 4 3 20h18zM12 10v4M12 17v.01':'M4 12h3l2-6 4 12 3-9 1.5 3H20');s.append(p);return s};
const icono=d=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(s.namespaceURI,'path');s.setAttribute('viewBox','0 0 24 24');p.setAttribute('d',d);s.append(p);return s};
const PAPELERA='M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5',REENVIAR='M14 5l7 6-7 6v-4c-6 0-9 2-11 6 0-7 4-10 11-10z';
let elegidas=new Set(),visibles=[];
function contar(){const n=elegidas.size,t=$('#todas');t.checked=n>0&&n==visibles.length;t.indeterminate=n>0&&n<visibles.length;$('#cuantas').textContent=n?L('{n} de {total}',{n,total:visibles.length}):L('Seleccionar todas');$('#b-borrar').hidden=$('#b-correo').hidden=!n;$('#seleccion').hidden=!visibles.length}
$('#todas').onchange=e=>{elegidas=new Set(e.target.checked?visibles:[]);document.querySelectorAll('.entrada input').forEach(x=>x.checked=elegidas.has(+x.value));contar()};
async function borrar(ids){if(!await preguntar({titulo:ids.length==1?L('¿Borrar esta conversación?'):L('¿Borrar estas {n} conversaciones?',{n:ids.length}),texto:L('Se eliminan los mensajes y las grabaciones, y no se puede deshacer. Los avisos que aún no hayan salido no se enviarán. El registro diario en texto se conserva.'),peligro:true}))return;
 await pedir('/api/borrar',{convs:ids});ids.forEach(i=>{elegidas.delete(i);delete vistas[i]});if(ids.includes(actual)){actual=0;document.body.classList.remove('en-chat');vacia()}decir(ids.length==1?L('Conversación borrada'):L('Conversaciones borradas'));firmaL='';lista()}
async function reenviar(d,n){const r=await pedir('/api/reenviar',d);decir(r.mensajes?L(r.mensajes==1?'Enviando 1 mensaje a {quien}':'Enviando {n} mensajes a {quien}',{n:r.mensajes,quien:r.destino}):L('Ya se está enviando'));firmaM='';mensajes()}
pulsar('#b-borrar',()=>borrar([...elegidas]));pulsar('#b-correo',async()=>{const n=elegidas.size;if(!E.avisos.destino)throw Error(L('Primero vincula un contacto de Delta Chat en el panel de control'));if(await preguntar({titulo:n==1?L('¿Enviar esta conversación por correo?'):L('¿Enviar estas {n} conversaciones por correo?',{n}),texto:L('Todos sus mensajes, con texto y audio, irán a {quien} por Delta Chat.',{quien:E.avisos.destino})})){await reenviar({convs:[...elegidas]});elegidas.clear();firmaL='';lista()}});
let vistas={};try{vistas=JSON.parse(recordar('vistas')||'{}')}catch{}
async function lista(){let l;try{l=await pedir(`/api/conversaciones?q=${encodeURIComponent($('#buscar').value)}${filtro?'&alertas=1':''}`)}catch{return}
 visibles=l.map(c=>c.id);elegidas=new Set([...elegidas].filter(i=>visibles.includes(i)));contar();const f=JSON.stringify([l,actual,vistas[actual]]);if(f==firmaL)return;firmaL=f;const foco=document.activeElement?.dataset?.id,cual=document.activeElement?.className;
 $('#conversaciones').replaceChildren(...(l.length?l.map(c=>{const b=el('button','conv'),a=el('span','avatar'+(c.alerta?' alerta':'')),d=el('div'),p=el('p'),t=el('time','',cuando(c.ultimo));b.dataset.id=c.id;
  if((vistas[c.id]||0)<c.ultimo&&c.id!=actual)b.classList.add('nueva');b.setAttribute('aria-current',c.id==actual);a.append(dibujo(c.alerta));p.append(el('b','',c.titulo),t);
  d.append(p,el('p','',c.alerta?L('Alerta: {palabras}',{palabras:c.palabras}):c.mensajes>1?c.final:new Date(c.inicio*1e3).toLocaleString(LOC,{dateStyle:'medium',timeStyle:'short'})));b.append(a,d);b.onclick=()=>abrir(c.id);const fila=el('div','entrada'+(c.id==actual?' actual':'')),m=el('label','marca'),x=el('input'),q=pulsar(el('button','icono papelera'),()=>borrar([c.id]));x.type='checkbox';x.value=c.id;x.checked=elegidas.has(c.id);x.dataset.id=c.id;x.className='casilla-conv';x.setAttribute('aria-label',L('Seleccionar: {titulo}',{titulo:c.titulo}));x.onchange=()=>{x.checked?elegidas.add(c.id):elegidas.delete(c.id);contar()};m.append(x);q.dataset.id=c.id;q.title=L('Borrar');q.setAttribute('aria-label',L('Borrar: {titulo}',{titulo:c.titulo}));q.append(icono(PAPELERA));fila.append(m,b,q);return fila}):[el('p','vacio',$('#buscar').value?L('Nada coincide con la búsqueda.'):filtro?L('Ninguna alerta por ahora.'):L('Aún no se ha oído nada. Las conversaciones del canal aparecerán aquí.'))]));
 if(foco)[...document.querySelectorAll(`#conversaciones [data-id="${foco}"]`)].find(x=>x.className.split(' ')[0]==cual.split(' ')[0]&&x.classList.contains('papelera')==cual.includes('papelera'))?.focus({preventScroll:true})}
function abrir(id){actual=id;firmaM='';document.body.classList.add('en-chat');mensajes(true);lista()}
$('#volver').onclick=()=>{document.body.classList.remove('en-chat');actual=0;lista();vacia()};
const TX={pendiente:L('Esperando el canal'),manual:L('Espera tu permiso'),emitiendo:L('Emitiendo…'),emitido:L('Emitido ✓'),caducado:L('No emitido: llegó tarde'),parado:L('Detenido'),error:L('No se pudo emitir')},AV={pendiente:L('Correo en cola'),en_cola:L('Correo saliendo'),enviado:L('Enviado al móvil ✓')};
function resaltar(p,t,palabras){const l=palabras.split(', ').filter(Boolean).map(plano);if(!l.length){p.textContent=t;return}
 for(const w of t.split(/([\p{L}\p{N}]+)/u)){const n=plano(w);p.append(n&&l.some(x=>x.endsWith('*')?n.startsWith(x.slice(0,-1)):x.split(' ').includes(n))?el('mark','',w):w)}}
function bocadillo(m){const tx=m.sentido=='tx',b=el('article','bocadillo'+(tx?' tx':'')+(m.palabras?' alerta':'')),p=el('p'),pie=el('div','pie');
 if(tx)b.append(el('p','autor',m.origen));const t=m.texto||(m.estado=='nuevo'?L('Transcribiendo…'):m.estado=='error'?L('No se pudo transcribir: escucha la grabación'):L('(Sin voz reconocible)'));resaltar(p,t,m.palabras);b.append(p);
 if(m.audio&&E.movil)b.append(pulsar(el('button','suave',L('Escuchar')),async()=>{const x=await pedir('/api/altavoz',{id:m.id});if(!x.suena)throw Error(L('No se puede usar el altavoz del móvil con el cable puesto'))}));else if(m.audio){const a=el('audio');a.controls=true;a.preload='none';a.src='/api/audio/'+m.id+'?v='+Math.round(m.segundos*10);b.append(a)}
 if(m.error)b.append(el('p','err',m.error));
 if(tx&&['manual','caducado','parado','error'].includes(m.tx))pie.append(pulsar(el('button','p',L('Emitir ahora')),async()=>{await pedir('/api/emitir',{id:m.id});mensajes()}));
 pie.append(el('span','',new Date((m.tx_fecha||m.fecha)*1e3).toLocaleTimeString(LOC)));if(m.segundos)pie.append(el('span','',m.segundos.toFixed(0)+' s'));for(const e of[tx&&TX[m.tx],AV[m.aviso]])if(e)pie.append(el('span','',e));if(m.estado!='nuevo'){const r=pulsar(el('button','texto reenviar'),()=>{if(!E.avisos.destino)throw Error(L('Primero vincula un contacto de Delta Chat en el panel de control'));return reenviar({ids:[m.id]})});r.title=L('Enviar por correo a Delta Chat');r.setAttribute('aria-label',L('Enviar este mensaje por correo a Delta Chat'));r.append(icono(REENVIAR));r.disabled=['pendiente','en_cola'].includes(m.aviso);pie.append(r)}b.append(pie);return b}
function vacia(){$('#cabecera').hidden=$('#redactar').hidden=true;$('#mensajes').replaceChildren(el('p','dia',L('Elige una conversación para leerla y escucharla')))}
async function mensajes(bajar){if(!actual)return;const id=actual;let c;try{c=await pedir('/api/conversaciones/'+id)}catch{return}if(id!=actual)return;
 const f=JSON.stringify(c);if(f==firmaM||(!bajar&&[...document.querySelectorAll('#mensajes audio')].some(a=>!a.paused)))return;firmaM=f;
 const M=$('#mensajes'),pegado=bajar||M.scrollHeight-M.scrollTop-M.clientHeight<80,l=c.lista,pal=[...new Set(l.flatMap(m=>m.palabras?m.palabras.split(', '):[]))];
 $('#cabecera').hidden=$('#redactar').hidden=false;const av=$('#c-avatar');av.className='avatar'+(c.alerta?' alerta':'');av.replaceChildren(dibujo(c.alerta));$('#c-titulo').textContent=l.find(m=>m.texto)?.texto||L('(Sin voz reconocible)');
 $('#c-datos').textContent=new Date(c.inicio*1e3).toLocaleString(LOC,{dateStyle:'medium',timeStyle:'short'})+' · '+(l.length==1?L('1 mensaje'):L('{n} mensajes',{n:l.length}))+(pal.length?' · '+L('Alerta: {palabras}',{palabras:pal.join(', ')}):'');
 const s=$('#c-seguir');s.textContent=c.seguir?L('Silenciar'):L('Seguir');s.title=c.seguir?L('Dejar de enviar esta conversación al móvil'):L('Enviar al móvil lo que siga en esta conversación');pulsar(s,async()=>{await pedir('/api/seguir',{conv:id,seguir:!c.seguir});mensajes()});
 let dia='';const n=[];for(const m of l){const d=new Date(m.fecha*1e3).toLocaleDateString(LOC,{weekday:'long',day:'numeric',month:'long'});if(d!=dia)n.push(el('p','dia',dia=d));n.push(bocadillo(m))}M.replaceChildren(...n);if(pegado)M.scrollTop=M.scrollHeight;
 vistas[id]=c.ultimo;recordar('vistas',JSON.stringify(vistas))}
document.querySelectorAll('[name=filtro]').forEach(r=>r.onchange=()=>{filtro=r.value;lista()});$('#buscar').oninput=lista;
const T=$('#texto');T.oninput=()=>{T.style.height='auto';T.style.height=T.scrollHeight+2+'px';$('#cuenta').textContent=T.value.length+'/1000'};T.onkeydown=e=>{if(e.key=='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('#redactar').requestSubmit()}};
$('#redactar').onsubmit=async e=>{e.preventDefault();if(!T.value.trim())return;try{await pedir('/api/responder',{conv:actual,texto:T.value});T.value='';T.oninput();mensajes(true)}catch(x){decir(x.message)}};

/* Asistente de volúmenes */
let paso=0,buenos=0,ruido=null,vigilar=()=>{};const medidor=()=>{const m=el('div','medidor');m.append(el('div','nivel'),el('i','umbral'));return m};
const guardar=d=>pedir('/api/config',d).then(estado);
const avisoCable=()=>{const c=el('div','consejo cable');verCable(c);return c},
verCable=c=>{const x=E.cable,[t,k]=x.entrada&&x.salida?[L('Cable detectado.'),'bien']:x.salida?[L('El móvil cree que son unos cascos sin micrófono: transmitirá, pero no oirá la radio.'),'mal']:x.entrada?[L('El móvil detecta solo el micrófono del cable: oirá la radio, pero no transmitirá.'),'mal']:[L('El móvil no detecta el cable. Mételo hasta el fondo, sin funda, y mira si arriba aparece el icono de cascos.'),'mal'];
 c.textContent=t+(k=='mal'?' ['+x.detalle+']':'');c.className='consejo cable '+k},
campo=(t,c)=>{const l=el('label','',t);l.append(c);return l},consejo=(t,c='')=>el('div','consejo '+c,t),puntos=(...x)=>{const u=el('ul');x.forEach(t=>u.append(el('li','',t)));return u};
const copiaDe=id=>{const s=$('#'+id).cloneNode(true);s.removeAttribute('id');s.removeAttribute('name');s.value=E.ajustes[id];s.onchange=()=>guardar({[id]:s.value}).catch(e=>decir(e.message));return s};
const deslizador=(k,min,max,step,u)=>{const d=el('div'),r=el('input'),o=el('output','nota',E.ajustes[k]+u);Object.assign(r,{type:'range',min,max,step,value:E.ajustes[k]});r.oninput=()=>o.textContent=r.value+u;r.onchange=()=>guardar({[k]:+r.value}).catch(e=>decir(e.message));d.append(r,o);d.poner=v=>{r.value=v;r.oninput();return guardar({[k]:+r.value})};return d};
const sonar=(t,tipo)=>pulsar(el('button','suave',t),()=>emitir(tipo));
const PASOS=[
 {t:L('Conecta la radio'),f(b){const i=el('div','banderas');i.append(...banderas());b.append(i,consejo(L('Durante estas pruebas vas a transmitir. Pon la radio en un canal libre que no sea el {canal} y baja la potencia si puedes.',{canal:E.ajustes.canal}),'mal'),
  ...(E.movil?[puntos(L('Une el móvil y el walkie con el cable APRS, bien metido por los dos lados.'),L('Activa el VOX del walkie con la sensibilidad más alta. Quita el roger beep, el pitido de las teclas y la doble escucha.'),L('Pon el mismo subtono (CTCSS o DCS) que use tu grupo, o ninguno.')),avisoCable(),consejo(L('Activa «No molestar» en el móvil: cada sonido saldría por la radio.'))]
  :[campo(L('Pasar a transmitir (PTT)'),(()=>{const s=copiaDe('ptt');s.onchange=()=>guardar({ptt:s.value,...(s.value!='vox'&&E.ajustes.vox_tono_ms==500?{vox_tono_ms:100}:{})}).then(()=>verPaso(0)).catch(e=>decir(e.message));return s})()),
  ...(porCable()?[puntos(L('Con la emisora apagada, conecta la interfaz: audio de recepción, audio de transmisión, PTT y masa.'),L('Elige aquí las tarjetas y el puerto. Después enciende la emisora, mejor con carga artificial.')),
   ...(E.ajustes.ptt=='serie'?[campo(L('Puerto'),copiaDe('ptt_puerto')),campo(L('Línea'),copiaDe('ptt_linea'))]:[campo(L('Dirección de rigctld'),copiaDe('rigctld'))])]
   :[puntos(L('Salida de altavoz de la radio → entrada de línea o micrófono del ordenador.'),L('Salida de auriculares del ordenador → entrada de micrófono de la radio.'),L('Activa el VOX en la radio. Si tiene retardo, elige cerca de 1 segundo.'))]),
  pulsar(el('button','suave',L('Buscar de nuevo')),async()=>{await sonidos(true);verPaso(0)}),
  campo(L('Audio desde la emisora'),copiaDe('dispositivo')),campo(L('Audio hacia la emisora'),copiaDe('salida')),consejo(L('En la salida hacia la radio, silencia los sonidos del sistema: cada pitido del ordenador saldría por antena.')),
  ...(porCable()?[sonar(L('Probar solo el PTT'),'ptt'),consejo(L('La emisora tiene que transmitir 1 segundo y volver. Si no transmite, prueba con DTR. Si se queda transmitiendo, desenchufa el USB.'))]:[])]))}},
 {t:L('Mide el silencio'),f(b){const r=consejo(L('Ajusta el squelch de la radio hasta que no se oiga ruido y espera 3 segundos sin que nadie hable.'));
  b.append(r,medidor(),el('p','nota lectura'),pulsar(el('button','suave',L('Medir ahora')),async()=>{const x=await pedir('/api/calibrar',{});ruido=x.ruido;const mal=x.ruido>-30;r.textContent=mal?L('Hay mucho ruido ({db} dB). Sube el squelch o baja el volumen de la radio y vuelve a medir.',{db:x.ruido}):L('Silencio a {db} dB. CH9 grabará a partir de {umbral} dB.',{db:x.ruido,umbral:x.umbral_db});r.className='consejo '+(mal?'mal':'bien');await estado()}))}},
 {t:L('Ajusta el volumen de la radio'),f(b){buenos=0;const r=consejo('');b.append(el('p','',L('Pide a alguien que hable desde otra radio, o abre el squelch un momento para oír el ruido de fondo. Mueve el volumen de la radio hasta que la barra quede en verde.')),medidor(),el('p','nota lectura'),r);
  vigilar=()=>{const s=E.escucha,u=E.ajustes.umbral_db;let t=L('Esperando voz…'),c='';if(s.activa&&s.nivel>=u){if(s.pico>-2){buenos=0;t=L('Demasiado alto: baja el volumen de la radio o la entrada del ordenador.');c='mal'}else if(s.nivel<Math.max(-38,u+6)){t=L('Muy bajo: sube el volumen de la radio.')}else{buenos++;t=L('Bien. Sigue hablando…')}}else if(buenos&&buenos<5)t=L('Falta un poco más de voz.');if(buenos>=5){t=L('Volumen correcto.');c='bien'}if(!s.activa)t=L('Sin sonido: {error}',{error:s.error});r.textContent=t;r.className='consejo '+c};vigilar()}},
 {t:L('Ajusta el volumen de transmisión'),f(b){const d=deslizador('nivel_tx',1,100,1,' %');b.append(el('p','',L('Emite el tono y mira la radio. Empieza bajo y sube poco a poco.')),campo(L('Nivel de transmisión'),d),sonar(L('Emitir tono de 2 segundos'),'tono'),
  porCable()?puntos(L('Sube el nivel hasta que el ALC o la potencia dejen de crecer, y baja un poco. Quita compresor, eco, roger beep y ganancia de micro.'),L('Se enciende: escucha desde otra radio. Si suena sucio o rasposo, baja el nivel.')):puntos(L('No se enciende la luz de transmisión: sube el nivel, o la sensibilidad del VOX.'),L('Se enciende: escucha desde otra radio. Si suena sucio o rasposo, baja el nivel.'),L('Se enciende sola sin emitir nada: baja la sensibilidad del VOX.')))}},
 {t:L('Comprueba que no se corta el principio'),f(b){const d=deslizador('vox_tono_ms',0,3000,50,' ms');b.append(el('p','',L('CH9 envía un pitido y después habla. Escucha desde otra radio: tiene que oírse «uno» entero.')),campo(L('Duración del pitido'),d));
  if(!E.modelos.listo_hablar)b.append(consejo(E.movil?L('Falta la voz de este idioma: instálala en el panel de control, en Voces del móvil.'):L('Falta la voz sintética. Cierra el asistente, pulsa Descargar y vuelve a abrirlo.'),'mal'));else b.append(sonar(L('Emitir pitido y contar hasta cinco'),'cuenta'),pulsar(el('button','suave',L('Se ha cortado el «uno»')),async()=>{await d.poner(Math.min(3000,+d.firstChild.value+200));decir(L('Pitido alargado. Vuelve a emitir'))}));
  if(!porCable())b.append(puntos(L('Se corta a mitad de la cuenta: sube el nivel de transmisión o el retardo del VOX.')))}},
 {t:L('Todo listo'),f(b){const a=E.ajustes;b.append(consejo(L('Vuelve a poner la radio en el canal {canal}.',{canal:E.ajustes.canal}),'mal'),puntos(L('Graba a partir de {db} dB.',{db:a.umbral_db}),L('Nivel de transmisión: {n} %.',{n:a.nivel_tx}),L('Pitido previo: {n} ms.',{n:a.vox_tono_ms}),E.avisos.destino?L('Las alertas llegan a {quien}.',{quien:E.avisos.destino}):L('Falta vincular Delta Chat: está en el panel de control, en Alertas.')),el('p','nota',L('Puedes repetir el asistente cuando cambies de radio, de cables o de volumen.')))}}];
function verPaso(n){paso=n;vigilar=()=>{};$('#a-titulo').textContent=PASOS[n].t;const c=$('#a-cuerpo');c.replaceChildren();PASOS[n].f(c);$('#a-pasos').replaceChildren(...PASOS.map((_,i)=>el('li',i<=n?'hecho':'')));$('#a-atras').disabled=!n;$('#a-seguir').textContent=n==PASOS.length-1?L('Terminar'):L('Siguiente');c.scrollTop=0}
async function abrirAsistente(){if(!E)return;await sonidos();verPaso(0);AS.showModal();estado()}
$('#abrir-asistente').onclick=$('#asistente2').onclick=abrirAsistente;$('#a-atras').onclick=()=>verPaso(paso-1);$('#a-seguir').onclick=()=>paso<PASOS.length-1?verPaso(paso+1):AS.close();$('#a-cerrar').onclick=()=>AS.close();
AS.onclose=()=>{vigilar=()=>{};if(E&&!E.ajustes.asistente_hecho)guardar({asistente_hecho:true}).catch(()=>{});if(E)volcar(E.ajustes)};

if(!LENGUA){const x=(navigator.languages||[navigator.language]).map(v=>v.slice(0,2).toLowerCase()).find(v=>v in IDIOMAS);ponerLengua(x||'es').catch(()=>{})}
else vacia(),(async function ciclo(){await estado();setTimeout(ciclo,AS.open?200:400)})(),(async function otro(){await lista();await mensajes();setTimeout(otro,1500)})();
