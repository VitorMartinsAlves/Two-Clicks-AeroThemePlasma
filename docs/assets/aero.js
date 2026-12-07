"use strict";
(() => {
const $=(s,root=document)=>root.querySelector(s), $$=(s,root=document)=>Array.from(root.querySelectorAll(s));
const storage={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{localStorage.setItem(k,v)}catch{}}};
let lang=document.documentElement.lang.toLowerCase().startsWith("pt")?"pt":"en";
let current=0;
const shots=$$("[data-shot]");
function gallery(n){if(!shots.length)return;current=(n+shots.length)%shots.length;const el=shots[current],caption=el.dataset[lang==="pt"?"captionPt":"captionEn"];$("#gallery-img").src=el.dataset.image;$("#gallery-img").alt=caption;$("#gallery-caption").textContent=caption;$("#gallery-counter").textContent=(current+1)+" / "+shots.length;shots.forEach((b,i)=>b.setAttribute("aria-pressed",String(i===current)))}
function setLanguage(){document.documentElement.lang=lang==="pt"?"pt-BR":"en";$$("[data-en][data-pt]").forEach(el=>{el.textContent=el.dataset[lang]});$$("[data-lang]").forEach(b=>{b.textContent=lang==="pt"?"EN":"PT-BR";b.setAttribute("aria-label",lang==="pt"?"Switch to English":"Mudar para português")});storage.set("atp-lang",lang);gallery(current);clock();filter()}
$("[data-lang]").forEach(b=>b.addEventListener("click",()=>{const next=new URL(b.href,location.href);next.search=location.search;next.hash=location.hash;b.href=next.href}));
const start=$("#start-menu"),toggle=$("#start-toggle");
function openStart(open){if(!start||!toggle)return;start.hidden=!open;toggle.setAttribute("aria-expanded",String(open));if(open)$("#start-search")?.focus()}
toggle?.addEventListener("click",()=>openStart(start.hidden));
document.addEventListener("click",e=>{if(start&&!start.hidden&&!start.contains(e.target)&&!toggle.contains(e.target))openStart(false)});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&start&&!start.hidden){openStart(false);toggle.focus()}});
$$(".start-menu a").forEach(a=>a.addEventListener("click",()=>openStart(false)));
function startSearch(){const q=$("#start-search").value.trim();location.href=(lang==="pt"?"nostalgia-pt-br.html":"nostalgia.html")+(q?"?q="+encodeURIComponent(q):"")}
$("[data-start-search]")?.addEventListener("click",startSearch);$("#start-search")?.addEventListener("keydown",e=>{if(e.key==="Enter")startSearch()});
const walls=["default","aqua","aurora"];let wall=storage.get("atp-wall");if(walls.includes(wall))document.body.dataset.wall=wall;
$$("[data-wallpaper]").forEach(b=>b.addEventListener("click",()=>{wall=walls[(walls.indexOf(document.body.dataset.wall||"default")+1)%walls.length];document.body.dataset.wall=wall;storage.set("atp-wall",wall)}));
function clock(){const now=new Date(),locale=lang==="pt"?"pt-BR":"en-US";const values={"#clock":now.toLocaleTimeString(locale,{hour:"2-digit",minute:"2-digit"}),"#date":now.toLocaleDateString(locale),"#gadget-date":now.toLocaleDateString(locale,{weekday:"long",month:"short",day:"numeric"}),"#cal-month":now.toLocaleDateString(locale,{month:"long"}),"#cal-day":String(now.getDate()),"#cal-weekday":now.toLocaleDateString(locale,{weekday:"long"})};Object.entries(values).forEach(([s,v])=>{if($(s))$(s).textContent=v});[["#hour-hand",(now.getHours()%12+now.getMinutes()/60)*30],["#minute-hand",(now.getMinutes()+now.getSeconds()/60)*6],["#second-hand",now.getSeconds()*6]].forEach(([s,deg])=>{if($(s))$(s).style.transform="rotate("+deg+"deg)"})}
setInterval(clock,1000);
const sticky=$("#sticky");if(sticky){const v=storage.get("atp-sticky");if(v!==null)sticky.value=v;sticky.addEventListener("input",()=>storage.set("atp-sticky",sticky.value))}
$$("[data-chime]").forEach(b=>b.addEventListener("click",async()=>{try{const AC=window.AudioContext||window.webkitAudioContext;if(!AC)return;const ctx=new AC();await ctx.resume();[523.25,659.25,783.99,1046.5].forEach((f,i)=>{const osc=ctx.createOscillator(),gain=ctx.createGain(),start=ctx.currentTime+i*.085;osc.type="sine";osc.frequency.value=f;gain.gain.setValueAtTime(.001,start);gain.gain.exponentialRampToValueAtTime(.08,start+.025);gain.gain.exponentialRampToValueAtTime(.001,start+.42);osc.connect(gain).connect(ctx.destination);osc.start(start);osc.stop(start+.44)});setTimeout(()=>ctx.close().catch(()=>{}),850)}catch{}}));
shots.forEach((b,i)=>b.addEventListener("click",()=>gallery(i)));
$("[data-gallery-prev]")?.addEventListener("click",()=>gallery(current-1));$("[data-gallery-next]")?.addEventListener("click",()=>gallery(current+1));
const dialog=$("#lightbox");
$("[data-lightbox]")?.addEventListener("click",()=>{if(!dialog)return;$("#lightbox-img").src=$("#gallery-img").src;$("#lightbox-img").alt=$("#gallery-img").alt;$("#lightbox-caption").textContent=$("#gallery-img").alt;if(dialog.showModal)dialog.showModal();else window.open($("#gallery-img").src,"_blank","noopener")});$("[data-close-lightbox]")?.addEventListener("click",()=>dialog?.close());
$$("[data-copy]").forEach(b=>b.addEventListener("click",async()=>{const el=document.getElementById(b.dataset.copy),status=$("#copy-status");try{await navigator.clipboard.writeText(el.textContent);status.textContent=lang==="pt"?"Comando copiado.":"Command copied."}catch{const range=document.createRange();range.selectNodeContents(el);getSelection().removeAllRanges();getSelection().addRange(range);status.textContent=lang==="pt"?"Texto selecionado: pressione Ctrl+C.":"Text selected: press Ctrl+C."}}));
const search=$("#archive-search"),items=$$(".archive-item"),groups=$$(".archive-group"),favButton=$("[data-favorites]");let favoritesOnly=false;let saved;try{saved=JSON.parse(storage.get("atp-favorites")||"[]")}catch{saved=[]}const favs=new Set(Array.isArray(saved)?saved:[]);
const keyFor=el=>el.dataset.category+"|"+el.dataset.name;
function updateFavorite(el){const yes=favs.has(keyFor(el)),b=$(".favorite",el);b.setAttribute("aria-pressed",String(yes));b.textContent=yes?"★":"☆"}
items.forEach(el=>{updateFavorite(el);$(".favorite",el).addEventListener("click",()=>{const key=keyFor(el);if(favs.has(key))favs.delete(key);else favs.add(key);storage.set("atp-favorites",JSON.stringify([...favs]));updateFavorite(el);filter()})});
const normalize=s=>s.toLocaleLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"");
function filter(){if(!search)return;const q=normalize(search.value.trim());let n=0;items.forEach(el=>{const matches=(!q||normalize(el.dataset.name+" "+el.dataset.category).includes(q))&&(!favoritesOnly||favs.has(keyFor(el)));el.hidden=!matches;if(matches)n++});groups.forEach(g=>g.hidden=!$$(".archive-item",g).some(i=>!i.hidden));$("#result-count").textContent=n+(lang==="pt"?" itens":" items");$("#no-results").hidden=n!==0}
if(search){search.value=new URLSearchParams(location.search).get("q")||"";search.addEventListener("input",filter)}
$("[data-clear]")?.addEventListener("click",()=>{search.value="";favoritesOnly=false;favButton.setAttribute("aria-pressed","false");filter();search.focus()});
favButton?.addEventListener("click",()=>{favoritesOnly=!favoritesOnly;favButton.setAttribute("aria-pressed",String(favoritesOnly));filter()});
$("[data-random]")?.addEventListener("click",()=>{const visible=items.filter(e=>!e.hidden);if(!visible.length)return;items.forEach(e=>e.classList.remove("highlight"));const el=visible[Math.floor(Math.random()*visible.length)];el.classList.add("highlight");el.scrollIntoView({block:"center",behavior:matchMedia("(prefers-reduced-motion: reduce)").matches?"instant":"smooth"});$("a",el).focus({preventScroll:true})});
$$(".category-nav a").forEach(a=>a.addEventListener("click",()=>{if(search.value||favoritesOnly){search.value="";favoritesOnly=false;favButton.setAttribute("aria-pressed","false");filter()}}));
$("[data-minimize]").forEach(b=>b.addEventListener("click",()=>{const win=b.closest(".window"),body=$(".window-body",win);body.hidden=!body.hidden;b.setAttribute("aria-expanded",String(!body.hidden));b.textContent=body.hidden?"+":"−";if(body.hidden&&win.classList.contains("maximized")){$("[data-maximize]",win).click()}}));
$("[data-maximize]").forEach(b=>b.addEventListener("click",()=>{const win=b.closest(".window"),body=$(".window-body",win);const on=!win.classList.contains("maximized");if(on){$(".window.maximized").forEach(other=>$("[data-maximize]",other).click());if(body.hidden)$("[data-minimize]",win).click()}win.classList.toggle("maximized",on);b.setAttribute("aria-pressed",String(on));document.body.classList.toggle("window-maximized",on)}));
document.addEventListener("keydown",e=>{if(e.key==="Escape"){const w=$(".window.maximized");if(w)$("[data-maximize]",w).click()}});
setLanguage();
})();