'use strict';
const $=s=>document.querySelector(s),panel=$('#vista-panel'),AS=$('#asistente');
let arranque=0,E=null,actual=0,cargado=false,firmaL='',firmaM='',qrPuesto=false,filtro='';
const recordar=(k,v)=>{try{if(v===undefined)return localStorage.getItem('ch9-'+k);localStorage.setItem('ch9-'+k,v)}catch{return null}};
const el=(t,c,x)=>{const n=document.createElement(t);if(c)n.className=c;if(x!==undefined)n.textContent=x;return n};
async function pedir(u,d){const r=await fetch(u,d===undefined?{}:{method:'POST',headers:{'X-CH9':'1','Content-Type':'application/json'},body:JSON.stringify(d)});const j=await r.json();if(!r.ok)throw Error(j.error);return j}
let reloj;function decir(t){const a=$('#aviso');($('dialog[open]')||document.body).append(a);a.textContent=t;a.hidden=false;clearTimeout(reloj);reloj=setTimeout(()=>a.hidden=true,5000)}
function pulsar(b,fn){b=typeof b=='string'?$(b):b;b.onclick=async()=>{b.disabled=true;try{await fn()}catch(e){decir(e.message)}finally{b.disabled=false}};return b}
const plano=t=>t.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();

/* Preguntas: OK o Cancelar. Con campo, devuelve lo escrito. */
function preguntar({titulo,texto='',ok='OK',peligro=false,campo,nota='',minimo=0}){const d=$('#pregunta'),f=$('#p-frase');$('#p-titulo').textContent=titulo;$('#p-texto').textContent=texto;$('#p-texto').hidden=!texto;$('#p-si').textContent=ok;$('#p-si').className='p'+(peligro?' peligro':'');
 $('#p-campo').hidden=!campo;f.previousElementSibling.textContent=campo||'';$('#p-nota').textContent=nota;f.value='';d.returnValue='no';
 d.querySelector('form').onsubmit=e=>{if(e.submitter?.id!='p-no'&&campo&&f.value&&f.value.length<minimo){e.preventDefault();$('#p-nota').textContent=`Usa al menos ${minimo} caracteres, o déjalo vacío.`}};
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
$('#fichero-fondo').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;try{let b;try{b=await createImageBitmap(f)}catch{throw Error('No puedo abrir esa imagen. Prueba con JPEG o PNG')}
 const k=Math.min(1,2560/Math.max(b.width,b.height)),c=document.createElement('canvas');c.width=Math.max(1,b.width*k);c.height=Math.max(1,b.height*k);const g=c.getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.drawImage(b,0,0,c.width,c.height);
 await subir('/api/fondo',await new Promise(r=>c.toBlob(r,'image/jpeg',.88)));ponerFondo('imagen',true);decir('Fondo cambiado')}catch(x){decir(x.message)}};

/* Estado */
const pos=db=>Math.max(0,Math.min(100,(db+90)/90*100));
const juicio=e=>!e.activa?['','Sin sonido']:e.pico>-2?['alto','Demasiado alto: se distorsiona']:e.nivel<E.ajustes.umbral_db?['bajo','En silencio']:e.nivel<-38?['bajo','Muy bajo']:['','Correcto'];
const historia=[],lienzo=$('#historia');
function dibujar(){const g=lienzo.getContext('2d'),w=lienzo.width=lienzo.clientWidth*devicePixelRatio,h=lienzo.height=76*devicePixelRatio,n=Math.floor(lienzo.clientWidth/4);while(historia.length>n)historia.shift();const a=w/n;
 historia.forEach((x,i)=>{const y=x[0]/100*h;g.fillStyle=x[1]=='tx'?'#ff9a8c':x[1]?'#8cc8ff':'#2b5f95';g.fillRect((n-historia.length+i)*a,h-y,a*.7,y)});g.fillStyle='#e6f0fb99';g.fillRect(0,h-pos(E.ajustes.umbral_db)/100*h,w,devicePixelRatio)}
async function estado(){try{E=await pedir('/api/estado')}catch{$('#estado').textContent='CH9 no responde. ¿Está cerrado?';$('#luz').className='mal';return}
 const s=E.escucha,v=E.avisos,m=E.modelos,tx=E.emision.activa;if(!cargado){cargado=true;await rellenar();if(!E.ajustes.asistente_hecho)abrirAsistente()}
 if(arranque&&arranque!=E.arranque)return location.reload();arranque=E.arranque;ponerFondo(E.ajustes.fondo);$('#nombre').textContent=E.ajustes.estacion;
 const mal=s.error?'Sin sonido: '+s.error:!m.listo_oir?'Graba, pero falta el modelo para transcribir':v.error||(!v.destino?'A la escucha, sin contacto al que avisar':'');
 $('#estado').textContent=tx?'Emitiendo…':s.grabando?'Recibiendo un mensaje…':mal||(s.activa?'Canal libre':'Abriendo el sonido…')+(E.sin_transcribir?` · ${E.sin_transcribir} sin transcribir`:'')+(E.avisos_por_enviar?` · ${E.avisos_por_enviar} avisos en cola`:'');
 $('#luz').className=tx||s.grabando?'uso':mal?'mal':'';$('#al-aire').hidden=!tx;
 historia.push([pos(s.nivel),tx?'tx':s.grabando]);dibujar();const[c,t]=juicio(s);
 document.querySelectorAll('.medidor').forEach(x=>{x.querySelector('.nivel').style.width=pos(s.nivel)+'%';x.querySelector('.nivel').className='nivel '+c;x.querySelector('.umbral').style.left=pos(E.ajustes.umbral_db)+'%'});
 document.querySelectorAll('.lectura').forEach(x=>x.textContent=s.activa?`${s.nivel} dB: ${t.toLowerCase()}`:s.error);
 const fr=$('#franja');fr.hidden=!(m.faltan.length||m.error);fr.firstElementChild.textContent=m.bajando?`Descargando ${m.bajando.split(':')[0].toLowerCase()}… ${m.progreso<95?m.progreso+' %':'descomprimiendo'}`:m.error||`Faltan por descargar: ${m.faltan.map(x=>x.replace(/ \(.*/,'')).join(' y ')} (${m.megas} MB). Después funciona sin internet.`;$('#bajar').hidden=!!m.bajando;
 const d=$('#t-destino');d.className=v.error?'err':v.destino?'ok':'';d.textContent=v.error||(v.destino?'Vinculado con '+v.destino:v.qr?'Escanéalo con Delta Chat en el móvil. No lo enseñes a nadie más: quien lo escanee primero recibirá las alertas y podrá hablar por la radio.':v.vinculando?'Preparando la cuenta…':'Todavía no hay contacto.');
 $('#vincular').hidden=!!v.destino||v.vinculando;$('#vincular').disabled=!v.listo;$('#prueba').hidden=$('#quitar').hidden=!v.destino;$('#cancelar').hidden=!v.qr;
 if(v.qr!=qrPuesto){qrPuesto=v.qr;$('#qr').hidden=!v.qr;if(v.qr)$('#qr').src='/api/qr.svg?'+Date.now()}
 $('#t-voz').textContent=m.listo_hablar?`Se leerá en voz alta: ${m.idiomas[E.ajustes.idioma]}. Cualquiera en el canal puede oírlo.`:'Falta la voz sintética: descárgala para emitir texto.';
 if(AS.open)vigilar()}

/* Panel */
async function rellenar(){const a=E.ajustes,m=E.modelos;for(const[k,v]of Object.entries(m.idiomas))$('#idioma').add(new Option(v,k));for(const[k,v]of Object.entries(m.opciones))$('#modelo').add(new Option(v,k));await sonidos();volcar(a)}
async function sonidos(){let d={entradas:[],salidas:[]};try{d=await pedir('/api/dispositivos')}catch{}
 for(const[id,l]of[['dispositivo',d.entradas],['salida',d.salidas]]){const s=$('#'+id),v=E.ajustes[id];s.length=1;l.forEach(x=>s.add(new Option(x,x)));if(v&&!l.includes(v))s.add(new Option(v+' (desconectada)',v));s.value=v}}
function volcar(a){for(const x of panel.elements)if(x.name&&x.type!='radio'&&x.name in a){if(x.type=='checkbox')x.checked=a[x.name];else x.value=x.name=='palabras'?a.palabras.join(', '):a[x.name]}}
function verPanel(si){$('#vista-lista').hidden=si;panel.hidden=!si;if(si&&E){volcar(E.ajustes);sonidos()}}
$('#abrir-panel').onclick=()=>verPanel(true);$('#cerrar-panel').onclick=()=>verPanel(false);
panel.onsubmit=async e=>{e.preventDefault();const d={};for(const x of panel.elements)if(x.name&&x.name!='fondo')d[x.name]=x.type=='checkbox'?x.checked:x.value;try{await pedir('/api/config',d);decir('Ajustes guardados');verPanel(false);estado()}catch(x){decir(x.message)}};
pulsar('#bajar',()=>pedir('/api/modelo',{}));pulsar('#vincular',()=>pedir('/api/vincular',{}));pulsar('#cancelar',()=>pedir('/api/desvincular',{}));
pulsar('#prueba',async()=>{await pedir('/api/prueba',{});decir('Prueba enviada a Delta Chat')});
pulsar('#quitar',async()=>{if(await preguntar({titulo:'¿Cambiar de contacto?',texto:'El actual dejará de recibir alertas y de poder responder.'}))await pedir('/api/desvincular',{})});
pulsar('#exportar',async()=>{const id=!!E.avisos.destino,r=await preguntar({titulo:'Exportar CH9',ok:'Exportar',texto:'Las conversaciones y los audios van sin cifrar dentro del .zip: guárdalo en un sitio seguro.',...(id?{campo:'Frase para proteger la identidad',minimo:12,nota:'Mínimo 12 caracteres. La necesitarás para recuperar Delta Chat. Si la dejas vacía, la identidad no se incluye.'}:{})});if(!r)return;
 decir('Preparando el .zip…');const x=await pedir('/api/exportar',{frase:r.frase||''}),a=el('a');a.href='/api/exportar/'+x.fichero;a.download=x.fichero;a.click();decir('Listo: '+x.fichero)});
$('#importar').onclick=()=>$('#fichero-zip').click();
$('#fichero-zip').onchange=async e=>{const f=e.target.files[0];e.target.value='';if(!f)return;const b=$('#importar');b.disabled=true;try{decir('Comprobando el .zip…');const i=await subir('/api/importar/subir',f);
 const r=await preguntar({titulo:'¿Cargar esta copia?',ok:'Cargar',peligro:true,texto:`Es del ${new Date(i.fecha*1e3).toLocaleString('es',{dateStyle:'long',timeStyle:'short'})}, con ${i.audios} ${i.audios==1?'audio':'audios'}.\n\nSustituye las conversaciones y los ajustes actuales, y CH9 se reinicia. Lo de ahora queda guardado en la carpeta «anterior».`,...(i.identidad?{campo:'Frase de la identidad',nota:'Si la dejas vacía, se conserva el contacto de Delta Chat que haya ahora. No uses la misma identidad en dos equipos a la vez.'}:{})});if(!r)return;
 decir('Cargando… CH9 se reiniciará solo.');await pedir('/api/importar',{frase:r.frase||''})}catch(x){decir(x.message)}finally{b.disabled=false}};
pulsar('#apagar',async()=>{if(await preguntar({titulo:'¿Apagar CH9?',texto:'Se dejará de vigilar el canal 9.',peligro:true})){await pedir('/api/apagar',{});decir('CH9 apagado')}});
pulsar('#parar',()=>pedir('/api/parar',{}));

/* Conversaciones */
const DIA=864e5,hoy=()=>new Date().setHours(0,0,0,0);
const cuando=s=>{const d=new Date(s*1e3),x=hoy();return d>=x?d.toLocaleTimeString('es',{hour:'2-digit',minute:'2-digit'}):d>=x-DIA?'Ayer':d.toLocaleDateString('es',{day:'numeric',month:'short'})};
const dibujo=(a)=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(s.namespaceURI,'path');s.setAttribute('viewBox','0 0 24 24');p.setAttribute('d',a?'M12 4 3 20h18zM12 10v4M12 17v.01':'M4 12h3l2-6 4 12 3-9 1.5 3H20');s.append(p);return s};
const icono=d=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(s.namespaceURI,'path');s.setAttribute('viewBox','0 0 24 24');p.setAttribute('d',d);s.append(p);return s};
const PAPELERA='M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v5M14 11v5',REENVIAR='M14 5l7 6-7 6v-4c-6 0-9 2-11 6 0-7 4-10 11-10z';
let elegidas=new Set(),visibles=[];
function contar(){const n=elegidas.size,t=$('#todas');t.checked=n>0&&n==visibles.length;t.indeterminate=n>0&&n<visibles.length;$('#cuantas').textContent=n?`${n} de ${visibles.length}`:'Seleccionar todas';$('#b-borrar').hidden=$('#b-correo').hidden=!n;$('#seleccion').hidden=!visibles.length}
$('#todas').onchange=e=>{elegidas=new Set(e.target.checked?visibles:[]);document.querySelectorAll('.entrada input').forEach(x=>x.checked=elegidas.has(+x.value));contar()};
const conversaciones=n=>n==1?'esta conversación':`estas ${n} conversaciones`;
async function borrar(ids){if(!await preguntar({titulo:`¿Borrar ${conversaciones(ids.length)}?`,texto:'Se eliminan los mensajes y las grabaciones, y no se puede deshacer. Los avisos que aún no hayan salido no se enviarán. El registro diario en texto se conserva.',peligro:true}))return;
 await pedir('/api/borrar',{convs:ids});ids.forEach(i=>{elegidas.delete(i);delete vistas[i]});if(ids.includes(actual)){actual=0;document.body.classList.remove('en-chat');vacia()}decir(ids.length==1?'Conversación borrada':'Conversaciones borradas');firmaL='';lista()}
async function reenviar(d,n){const r=await pedir('/api/reenviar',d);decir(r.mensajes?`Enviando ${r.mensajes} ${r.mensajes==1?'mensaje':'mensajes'} a ${r.destino}`:'Ya se está enviando');firmaM='';mensajes()}
pulsar('#b-borrar',()=>borrar([...elegidas]));pulsar('#b-correo',async()=>{const n=elegidas.size;if(!E.avisos.destino)throw Error('Primero vincula un contacto de Delta Chat en el panel de control');if(await preguntar({titulo:`¿Enviar ${conversaciones(n)} por correo?`,texto:`Todos sus mensajes, con texto y audio, irán a ${E.avisos.destino} por Delta Chat.`})){await reenviar({convs:[...elegidas]});elegidas.clear();firmaL='';lista()}});
let vistas={};try{vistas=JSON.parse(recordar('vistas')||'{}')}catch{}
async function lista(){let l;try{l=await pedir(`/api/conversaciones?q=${encodeURIComponent($('#buscar').value)}${filtro?'&alertas=1':''}`)}catch{return}
 visibles=l.map(c=>c.id);elegidas=new Set([...elegidas].filter(i=>visibles.includes(i)));contar();const f=JSON.stringify([l,actual,vistas[actual]]);if(f==firmaL)return;firmaL=f;const foco=document.activeElement?.dataset?.id,cual=document.activeElement?.className;
 $('#conversaciones').replaceChildren(...(l.length?l.map(c=>{const b=el('button','conv'),a=el('span','avatar'+(c.alerta?' alerta':'')),d=el('div'),p=el('p'),t=el('time','',cuando(c.ultimo));b.dataset.id=c.id;
  if((vistas[c.id]||0)<c.ultimo&&c.id!=actual)b.classList.add('nueva');b.setAttribute('aria-current',c.id==actual);a.append(dibujo(c.alerta));p.append(el('b','',c.titulo),t);
  d.append(p,el('p','',c.alerta?'Alerta: '+c.palabras:c.mensajes>1?c.final:new Date(c.inicio*1e3).toLocaleString('es',{dateStyle:'medium',timeStyle:'short'})));b.append(a,d);b.onclick=()=>abrir(c.id);const fila=el('div','entrada'+(c.id==actual?' actual':'')),m=el('label','marca'),x=el('input'),q=pulsar(el('button','icono papelera'),()=>borrar([c.id]));x.type='checkbox';x.value=c.id;x.checked=elegidas.has(c.id);x.dataset.id=c.id;x.className='casilla-conv';x.setAttribute('aria-label','Seleccionar: '+c.titulo);x.onchange=()=>{x.checked?elegidas.add(c.id):elegidas.delete(c.id);contar()};m.append(x);q.dataset.id=c.id;q.title='Borrar';q.setAttribute('aria-label','Borrar: '+c.titulo);q.append(icono(PAPELERA));fila.append(m,b,q);return fila}):[el('p','vacio',$('#buscar').value?'Nada coincide con la búsqueda.':filtro?'Ninguna alerta por ahora.':'Aún no se ha oído nada. Las conversaciones del canal aparecerán aquí.')]));
 if(foco)[...document.querySelectorAll(`#conversaciones [data-id="${foco}"]`)].find(x=>x.className.split(' ')[0]==cual.split(' ')[0]&&x.classList.contains('papelera')==cual.includes('papelera'))?.focus({preventScroll:true})}
function abrir(id){actual=id;firmaM='';document.body.classList.add('en-chat');mensajes(true);lista()}
$('#volver').onclick=()=>{document.body.classList.remove('en-chat');actual=0;lista();vacia()};
const TX={pendiente:'Esperando el canal',manual:'Espera tu permiso',emitiendo:'Emitiendo…',emitido:'Emitido ✓',caducado:'No emitido: llegó tarde',parado:'Detenido',error:'No se pudo emitir'},AV={pendiente:'Correo en cola',en_cola:'Correo saliendo',enviado:'Enviado al móvil ✓'};
function resaltar(p,t,palabras){const l=palabras.split(', ').filter(Boolean).map(plano);if(!l.length){p.textContent=t;return}
 for(const w of t.split(/([\p{L}\p{N}]+)/u)){const n=plano(w);p.append(n&&l.some(x=>x.endsWith('*')?n.startsWith(x.slice(0,-1)):x.split(' ').includes(n))?el('mark','',w):w)}}
function bocadillo(m){const tx=m.sentido=='tx',b=el('article','bocadillo'+(tx?' tx':'')+(m.palabras?' alerta':'')),p=el('p'),pie=el('div','pie');
 if(tx)b.append(el('p','autor',m.origen));const t=m.texto||(m.estado=='nuevo'?'Transcribiendo…':m.estado=='error'?'No se pudo transcribir: escucha la grabación':'(Sin voz reconocible)');resaltar(p,t,m.palabras);b.append(p);
 if(m.audio){const a=el('audio');a.controls=true;a.preload='none';a.src='/api/audio/'+m.id+'?v='+Math.round(m.segundos*10);b.append(a)}
 if(m.error)b.append(el('p','err',m.error));
 if(tx&&['manual','caducado','parado','error'].includes(m.tx))pie.append(pulsar(el('button','p','Emitir ahora'),async()=>{await pedir('/api/emitir',{id:m.id});mensajes()}));
 pie.append(el('span','',new Date((m.tx_fecha||m.fecha)*1e3).toLocaleTimeString('es')));if(m.segundos)pie.append(el('span','',m.segundos.toFixed(0)+' s'));for(const e of[tx&&TX[m.tx],AV[m.aviso]])if(e)pie.append(el('span','',e));if(m.estado!='nuevo'){const r=pulsar(el('button','texto reenviar'),()=>{if(!E.avisos.destino)throw Error('Primero vincula un contacto de Delta Chat en el panel de control');return reenviar({ids:[m.id]})});r.title='Enviar por correo a Delta Chat';r.setAttribute('aria-label','Enviar este mensaje por correo a Delta Chat');r.append(icono(REENVIAR));r.disabled=['pendiente','en_cola'].includes(m.aviso);pie.append(r)}b.append(pie);return b}
function vacia(){$('#cabecera').hidden=$('#redactar').hidden=true;$('#mensajes').replaceChildren(el('p','dia','Elige una conversación para leerla y escucharla'))}
async function mensajes(bajar){if(!actual)return;const id=actual;let c;try{c=await pedir('/api/conversaciones/'+id)}catch{return}if(id!=actual)return;
 const f=JSON.stringify(c);if(f==firmaM||(!bajar&&[...document.querySelectorAll('#mensajes audio')].some(a=>!a.paused)))return;firmaM=f;
 const M=$('#mensajes'),pegado=bajar||M.scrollHeight-M.scrollTop-M.clientHeight<80,l=c.lista,pal=[...new Set(l.flatMap(m=>m.palabras?m.palabras.split(', '):[]))];
 $('#cabecera').hidden=$('#redactar').hidden=false;const av=$('#c-avatar');av.className='avatar'+(c.alerta?' alerta':'');av.replaceChildren(dibujo(c.alerta));$('#c-titulo').textContent=l.find(m=>m.texto)?.texto||'(Sin voz reconocible)';
 $('#c-datos').textContent=new Date(c.inicio*1e3).toLocaleString('es',{dateStyle:'medium',timeStyle:'short'})+` · ${l.length} ${l.length==1?'mensaje':'mensajes'}`+(pal.length?' · alerta: '+pal.join(', '):'');
 const s=$('#c-seguir');s.textContent=c.seguir?'Silenciar':'Seguir';s.title=c.seguir?'Dejar de enviar esta conversación al móvil':'Enviar al móvil lo que siga en esta conversación';pulsar(s,async()=>{await pedir('/api/seguir',{conv:id,seguir:!c.seguir});mensajes()});
 let dia='';const n=[];for(const m of l){const d=new Date(m.fecha*1e3).toLocaleDateString('es',{weekday:'long',day:'numeric',month:'long'});if(d!=dia)n.push(el('p','dia',dia=d));n.push(bocadillo(m))}M.replaceChildren(...n);if(pegado)M.scrollTop=M.scrollHeight;
 vistas[id]=c.ultimo;recordar('vistas',JSON.stringify(vistas))}
document.querySelectorAll('[name=filtro]').forEach(r=>r.onchange=()=>{filtro=r.value;lista()});$('#buscar').oninput=lista;
const T=$('#texto');T.oninput=()=>{T.style.height='auto';T.style.height=T.scrollHeight+2+'px';$('#cuenta').textContent=T.value.length+'/1000'};T.onkeydown=e=>{if(e.key=='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('#redactar').requestSubmit()}};
$('#redactar').onsubmit=async e=>{e.preventDefault();if(!T.value.trim())return;try{await pedir('/api/responder',{conv:actual,texto:T.value});T.value='';T.oninput();mensajes(true)}catch(x){decir(x.message)}};

/* Asistente de volúmenes */
let paso=0,buenos=0,ruido=null,vigilar=()=>{};const medidor=()=>{const m=el('div','medidor');m.append(el('div','nivel'),el('i','umbral'));return m};
const guardar=d=>pedir('/api/config',d).then(estado);
const campo=(t,c)=>{const l=el('label','',t);l.append(c);return l},consejo=(t,c='')=>el('div','consejo '+c,t),puntos=(...x)=>{const u=el('ul');x.forEach(t=>u.append(el('li','',t)));return u};
const copiaDe=id=>{const s=$('#'+id).cloneNode(true);s.removeAttribute('id');s.removeAttribute('name');s.value=E.ajustes[id];s.onchange=()=>guardar({[id]:s.value}).catch(e=>decir(e.message));return s};
const deslizador=(k,min,max,step,u)=>{const d=el('div'),r=el('input'),o=el('output','nota',E.ajustes[k]+u);Object.assign(r,{type:'range',min,max,step,value:E.ajustes[k]});r.oninput=()=>o.textContent=r.value+u;r.onchange=()=>guardar({[k]:+r.value}).catch(e=>decir(e.message));d.append(r,o);d.poner=v=>{r.value=v;r.oninput();return guardar({[k]:+r.value})};return d};
const sonar=(t,tipo)=>pulsar(el('button','suave',t),async()=>{await pedir('/api/emision',{tipo});await new Promise(r=>setTimeout(r,700));while(E.emision.activa)await new Promise(r=>setTimeout(r,200));if(E.emision.error)throw Error(E.emision.error)});
const PASOS=[
 {t:'Conecta la radio',f(b){b.append(consejo('Durante estas pruebas vas a transmitir. Pon la radio en un canal libre que no sea el 9 y baja la potencia si puedes.','mal'),
  puntos('Salida de altavoz de la radio → entrada de línea o micrófono del ordenador.','Salida de auriculares del ordenador → entrada de micrófono de la radio.','Activa el VOX en la radio. Si tiene retardo, elige cerca de 1 segundo.'),
  campo('Audio desde la emisora',copiaDe('dispositivo')),campo('Audio hacia la emisora',copiaDe('salida')),consejo('En la salida hacia la radio, silencia los sonidos del sistema: cada pitido del ordenador saldría por antena.'))}},
 {t:'Mide el silencio',f(b){const r=consejo('Ajusta el squelch de la radio hasta que no se oiga ruido y espera 3 segundos sin que nadie hable.');
  b.append(r,medidor(),el('p','nota lectura'),pulsar(el('button','suave','Medir ahora'),async()=>{const x=await pedir('/api/calibrar',{});ruido=x.ruido;const mal=x.ruido>-30;r.textContent=mal?`Hay mucho ruido (${x.ruido} dB). Sube el squelch o baja el volumen de la radio y vuelve a medir.`:`Silencio a ${x.ruido} dB. CH9 grabará a partir de ${x.umbral_db} dB.`;r.className='consejo '+(mal?'mal':'bien');await estado()}))}},
 {t:'Ajusta el volumen de la radio',f(b){buenos=0;const r=consejo('');b.append(el('p','','Pide a alguien que hable desde otra radio, o abre el squelch un momento para oír el ruido de fondo. Mueve el volumen de la radio hasta que la barra quede en verde.'),medidor(),el('p','nota lectura'),r);
  vigilar=()=>{const s=E.escucha,u=E.ajustes.umbral_db;let t='Esperando voz…',c='';if(s.activa&&s.nivel>=u){if(s.pico>-2){buenos=0;t='Demasiado alto: baja el volumen de la radio o la entrada del ordenador.';c='mal'}else if(s.nivel<Math.max(-38,u+6)){t='Muy bajo: sube el volumen de la radio.'}else{buenos++;t='Bien. Sigue hablando…'}}else if(buenos&&buenos<5)t='Falta un poco más de voz.';if(buenos>=5){t='Volumen correcto.';c='bien'}if(!s.activa)t='Sin sonido: '+s.error;r.textContent=t;r.className='consejo '+c};vigilar()}},
 {t:'Ajusta el volumen de transmisión',f(b){const d=deslizador('nivel_tx',1,100,1,' %');b.append(el('p','','Emite el tono y mira la radio. Empieza bajo y sube poco a poco.'),campo('Nivel de transmisión',d),sonar('Emitir tono de 2 segundos','tono'),
  puntos('No se enciende la luz de transmisión: sube el nivel, o la sensibilidad del VOX.','Se enciende: escucha desde otra radio. Si suena sucio o rasposo, baja el nivel.','Se enciende sola sin emitir nada: baja la sensibilidad del VOX.'))}},
 {t:'Comprueba que no se corta el principio',f(b){const d=deslizador('vox_tono_ms',0,3000,50,' ms');b.append(el('p','','CH9 envía un pitido para abrir el VOX y después habla. Escucha desde otra radio: tiene que oírse «uno» entero.'),campo('Duración del pitido',d));
  if(!E.modelos.listo_hablar)b.append(consejo('Falta la voz sintética. Cierra el asistente, pulsa Descargar y vuelve a abrirlo.','mal'));else b.append(sonar('Emitir pitido y contar hasta cinco','cuenta'),pulsar(el('button','suave','Se ha cortado el «uno»'),async()=>{await d.poner(Math.min(3000,+d.firstChild.value+200));decir('Pitido alargado. Vuelve a emitir')}));
  b.append(puntos('Se corta a mitad de la cuenta: sube el nivel de transmisión o el retardo del VOX.'))}},
 {t:'Todo listo',f(b){const a=E.ajustes;b.append(consejo('Vuelve a poner la radio en el canal 9.','mal'),puntos(`Graba a partir de ${a.umbral_db} dB.`,`Nivel de transmisión: ${a.nivel_tx} %.`,`Pitido para el VOX: ${a.vox_tono_ms} ms.`,E.avisos.destino?`Las alertas llegan a ${E.avisos.destino}.`:'Falta vincular Delta Chat: está en el panel de control, en Alertas.'),el('p','nota','Puedes repetir el asistente cuando cambies de radio, de cables o de volumen.'))}}];
function verPaso(n){paso=n;vigilar=()=>{};$('#a-titulo').textContent=PASOS[n].t;const c=$('#a-cuerpo');c.replaceChildren();PASOS[n].f(c);$('#a-pasos').replaceChildren(...PASOS.map((_,i)=>el('li',i<=n?'hecho':'')));$('#a-atras').disabled=!n;$('#a-seguir').textContent=n==PASOS.length-1?'Terminar':'Siguiente';c.scrollTop=0}
async function abrirAsistente(){if(!E)return;await sonidos();verPaso(0);AS.showModal();estado()}
$('#abrir-asistente').onclick=$('#asistente2').onclick=abrirAsistente;$('#a-atras').onclick=()=>verPaso(paso-1);$('#a-seguir').onclick=()=>paso<PASOS.length-1?verPaso(paso+1):AS.close();$('#a-cerrar').onclick=()=>AS.close();
AS.onclose=()=>{vigilar=()=>{};if(E&&!E.ajustes.asistente_hecho)guardar({asistente_hecho:true}).catch(()=>{});if(E)volcar(E.ajustes)};

vacia();(async function ciclo(){await estado();setTimeout(ciclo,AS.open?200:400)})();(async function otro(){await lista();await mensajes();setTimeout(otro,1500)})();
