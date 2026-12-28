/* The reading voice, shared by the start page and every game. It reads big messages, stories and questions out loud,
   and any words you point at or tap. Recordings are in voice-<page>.mp3 (many short clips end to end) with their
   places in voice-<page>.json; lines that change, such as scores, are joined up from
   recorded words and numbers. Only a word with no recording uses the device's own voice, British if it has one. */
{const PAGE=(location.pathname.split('/').pop()||'index').replace(/\.html$/,'')||'index',GAME=PAGE!=='index';
let on=true;try{on=localStorage.getItem('reading-voice')!=='off'}catch(e){}if(location.hash==='#quiet')on=false;
const key=s=>s.toLowerCase().replace(/[’']/g,'').replace(/[^a-z0-9$]+/g,' ').trim(),missed=new Set(),said=[];
let map=null,bytes=null,ac=null,src=null,run=0,busy=false,awake=false,wait=null;
fetch('voice-'+PAGE+'.json').then(r=>r.json()).then(j=>map=j).catch(()=>{});
/* fetch the recordings the first time they are needed */
let load=null;const get=()=>load||(load=fetch('voice-'+PAGE+'.mp3').then(r=>r.arrayBuffer()).then(b=>bytes=b).catch(()=>{load=null}));
const wake=()=>{awake=true;if(!on)return;get();try{ac||(ac=new(window.AudioContext||webkitAudioContext)());if(ac.state!=='running')ac.resume()}catch(e){}};
for(const t of['pointerdown','keydown','touchend'])addEventListener(t,wake,true);
const british=()=>{const l=speechSynthesis.getVoices();return l.find(v=>/en[-_]GB/i.test(v.lang)&&/female|sonia|libby|kate|serena|martha|hazel/i.test(v.name))||l.find(v=>/en[-_]GB/i.test(v.lang))||l.find(v=>/en[-_](AU|IE|ZA)/i.test(v.lang))};
try{speechSynthesis.getVoices()}catch(e){}
/* whole text if there is a recording of it, or else sentence by sentence, or else piece by piece ("Whoops", "3", "thousand", "790", "dollars") */
const count=n=>{n=Math.floor(n);const o=[];for(const[v,w]of[[1e6,'million'],[1e3,'thousand']])if(n>=v){o.push(count(n/v),w);n%=v;if(n&&n<100)o.push('and')}if(n>100){o.push(Math.floor(n/100),'hundred');n%=100;if(n)o.push('and')}if(n||!o.length)o.push(n);return o.join(' ')};
const spell=s=>s.replace(/(\d),(?=\d{3})/g,'$1').replace(/\$(\d+)/g,'$1 dollars').replace(/(\d+)\.(\d+)/g,(m,a,b)=>a+' point '+[...b].join(' ')).replace(/\d+/g,m=>m.length>1&&m[0]==='0'?[...m].join(' '):count(+m));
const pieces=s=>{const o=[];for(const c of spell(s).split(/[:;,()]\s*/)){const w=key(c).split(' ').filter(Boolean);for(let i=0;i<w.length;){let j=Math.min(w.length,i+24);while(j>i&&!map[w.slice(i,j).join(' ')])j--;if(j===i){/* no recording of a plural? say the word for one of them */const q=PAGE==='book'&&[w.slice(i,i+3),w.slice(i,i+2),[w[i]]].flatMap(a=>{const t=a.join(' ');return[t.replace(/ies$/,'y'),t.replace(/s$/,''),t.replace(/es$/,'')].map(x=>[x,a.length])}).find(([x])=>map[x]);if(!q)return null;o.push(q[0]);i+=q[1];continue}o.push(w.slice(i,j).join(' '));i=j}}return o};
const parts=s=>{if(map?.[key(s)])return[s];const l=(s.match(/(?:[^.!?\n]|[.!?](?!["']?(?:\s|$)))+(?:[.!?]+["']?|\n|$)/g)||[s]).map(x=>x.trim()).filter(x=>key(x));return l.flatMap(x=>map?.[key(x)]||!map?x:pieces(x)||x)};
const clip=async(s,n)=>{const c=map?.[key(s)];if(!c||!ac)return false;if(!bytes)await get();if(!bytes||n!==run)return!!bytes;let b;try{b=await ac.decodeAudioData(bytes.slice(c[0],c[0]+c[1]))}catch(e){return false}if(n!==run)return true;
 return new Promise(r=>{src=ac.createBufferSource();src.buffer=b;src.connect(ac.destination);src.onended=()=>r(true);src.start();setTimeout(()=>r(true),b.duration*1000+400)})};
const device=s=>new Promise(r=>{try{const u=new SpeechSynthesisUtterance(s),v=british();u.lang='en-GB';if(v)u.voice=v;u.rate=.95;u.onend=u.onerror=()=>r();speechSynthesis.speak(u);setTimeout(r,1500+s.length*110)}catch(e){r()}});
function hush(){run++;busy=false;wait=null;try{src?.stop()}catch(e){}src=null;try{speechSynthesis.cancel()}catch(e){}}
/* how: 'now' stops whatever is being read, 'next' waits its turn, 'idle' only if nothing is being read */
async function say(s,how='now'){s=(s||'').replace(/[ \t]+/g,' ').trim();if(!on||!awake||!key(s))return;if(GAME&&document.getElementById('mute')?.textContent==='Sound off')return;
 if(busy&&how==='idle')return;if(busy&&how==='next'){wait=s;return}hush();const n=run;busy=true;wake();said.push(s);if(said.length>400)said.shift();
 for(const p of parts(s)){if(n!==run)return;if(!await clip(p,n)){if(n!==run)return;missed.add(p);await device(p)}}
 if(n!==run)return;busy=false;const w=wait;wait=null;if(w)return say(w)}
/* ---------- the words in an element, with a stop between lines ---------- */
const words=e=>{const o=[];(function go(n){for(const c of n.childNodes)if(c.nodeType===3){const t=c.data.replace(/\s+/g,' ').trim();if(t)o.push(t)}else if(c.nodeType===1&&!/^(CANVAS|IMG|SVG|STYLE|SCRIPT)$/i.test(c.tagName)&&c.getAttribute('aria-hidden')!=='true')go(c)})(e);return o};
const text=e=>words(e).reduce((a,t)=>a+(a?/[.!?:,]$/.test(a)?' ':e.querySelector('kbd')?' ':'. ':'')+t,'');
/* ---------- pointing at words reads them ---------- */
let over=null,timer=0;const UI='button,h1,h2,p,li,label,.keys>span,#keys>span,#how>span',playing=()=>{const h=document.getElementById('how');return h?.matches('[role=dialog]:not([hidden])')&&!h.querySelector('video')?.paused},find=t=>{if(playing()||!t?.closest||t.closest('#pads,#stick,#dlg,canvas,input'))return null;const e=t.closest(UI);return e&&text(e).length<420?e:null};
addEventListener('pointerover',e=>{if(e.pointerType!=='mouse'||document.querySelector('.reading'))return;const t=find(e.target);if(t===over)return;over=t;clearTimeout(timer);if(t&&!document.pointerLockElement)timer=setTimeout(()=>{if(over===t&&t.isConnected&&!playing())say(text(t),busy&&!pointed?'next':'now');pointed=true},320)},{passive:true});
/* a press is not pointing: forget the words it was about to read */
addEventListener('pointerdown',()=>clearTimeout(timer),true);
let pointed=false,tab=0;addEventListener('pointerup',e=>{if(e.pointerType==='mouse')return;const t=find(e.target);if(t&&!(t.tagName==='BUTTON'&&/^(voice|video|home)$/.test(t.className)))say(text(t))},{passive:true});
addEventListener('keydown',e=>{if(e.code==='Tab')tab=Date.now()});addEventListener('focusin',e=>{if(Date.now()-tab<400){const t=find(e.target);if(t)say(text(t))}});
/* ---------- things the game says by itself ---------- */
const $=i=>document.getElementById(i),seen=e=>e&&(e.checkVisibility?e.checkVisibility({opacityProperty:true,visibilityProperty:true}):e.offsetParent!==null)&&(()=>{for(let p=e;p&&p!==document.body;p=p.parentElement)if(+getComputedStyle(p).opacity<.3)return false;return true})();
const W=[[()=>{const t=window.game?.talk;if(!t||!seen($('court')))return'';if(t.ask)return[...$('ans').children].map(text).join('. ');return t.l&&t.i>=0?t.l[t.i]?.[1]:''},'now',PAGE==='hole'],
 [()=>seen($('capT'))?text($('capT')):'','now',PAGE==='walrus'],[()=>seen($('sP'))?text($('sT'))+'. '+$('sP').textContent:'','now',PAGE==='walrus'],
 [()=>seen($('eT'))?text($('eT'))+'. '+text($('eP')):'','now',!!$('eT')],[()=>seen($('eHead'))?text($('eHead'))+'. '+text($('eBody')):'','now',PAGE==='tumbledown'],[()=>seen($('oHead'))?text($('oHead'))+'. '+text($('oBody')):'','now',PAGE==='goat'],
 [()=>seen($('dL'))?$('dL').textContent:'','now',PAGE==='sprout'],[()=>seen($('sheet'))&&!$('sheet').className?words($('sheet').firstChild).slice(0,-1).join('. ').replace(/:\. /g,': '):'','now',PAGE==='sprout'],[()=>seen($('map'))&&!/left$/.test($('map').textContent)&&$('map').lastElementChild?$('map').lastElementChild.textContent:'','idle',PAGE==='sprout'],
 [()=>seen($('gP'))?text($('gP')):'','now',PAGE==='teapot'],[()=>PAGE==='goat'&&!$('big').classList.contains('go')?'':seen($('big'))?text($('big')):'','next',!!$('big')],
 [()=>seen($('ev'))&&!/Nobody/.test($('ev').textContent)?$('ev').textContent:'','idle',PAGE==='battle'],
 [()=>seen($('prob'))?$('prob').textContent:'','now',PAGE==='book'],[()=>seen($('cap'))?$('cap').textContent:'',PAGE==='book'?'next':'now',PAGE==='book'],
 [()=>seen($('tip'))?text($('tip')):'','idle',!!$('tip')],[()=>seen($('info'))?text($('info')).replace(/^Red \d+, blue \d+\.\s*/,''):'','idle',PAGE==='battle'],[()=>seen($('news'))?text($('news')):'','idle',PAGE==='goat']].filter(w=>w[2]).map(w=>({f:w[0],how:w[1],was:'',now:''}));
if(GAME)setInterval(()=>{if(!on||!awake||document.hidden)return;for(const w of W){let t='';try{t=w.f()||''}catch(e){}if(t!==w.now){w.now=t;continue}if(t===w.was)continue;w.was=t;if(t){pointed=false;say(t,w.how)}}},120);
/* ---------- on and off ---------- */
const label=()=>{for(const b of document.querySelectorAll('button.voice'))b.textContent=on?'Voice on':'Voice off'};
function set(v,tell){on=v;if(!v)hush();try{localStorage.setItem('reading-voice',v?'on':'off')}catch(e){}label();if(tell&&GAME&&parent!==self)parent.postMessage(v?'voice-on':'voice-off','*');dispatchEvent(new Event('voicechange'));if(v&&tell){wake();say('Voice on')}}
if(GAME)for(const h of document.querySelectorAll('.home')){const b=document.createElement('button');b.type='button';b.className='voice';h.before(b)}
document.addEventListener('click',e=>{const b=e.target.closest?.('button');if(!b)return;if(b.classList.contains('voice'))set(!on,true);else if(b.matches('.video,.home'))hush()});
addEventListener('pagehide',hush);label();
window.voice={parts,say,hush,set,text,missed,said,key,get on(){return on},get busy(){return busy},get map(){return map}}}
