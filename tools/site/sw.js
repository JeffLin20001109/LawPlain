// 離線與自動更新。HASH 由 pack_site.py 填入，內容一變瀏覽器就會下載新版。
const HASH='/*HASH*/', PREFIX='lawplain-', NAME=PREFIX+HASH, FILES=['manifest.webmanifest','icon.svg','icon-192.png','icon-512.png','icon-maskable.png'];
const ROOT=new URL('./',self.location).href;
self.addEventListener('install',e=>e.waitUntil((async()=>{
  const r=await fetch('index.html?v='+HASH,{cache:'no-cache'});if(!r.ok)throw new Error('HTTP '+r.status);
  const b=await r.arrayBuffer(),h=[...new Uint8Array(await crypto.subtle.digest('SHA-256',b))].map(x=>x.toString(16).padStart(2,'0')).join('');
  if(h!==HASH)throw new Error('內容不完整或還沒同步，下次再試'); // 安裝失敗時繼續用舊版
  const c=await caches.open(NAME);
  await c.put(ROOT,new Response(b,{headers:{'Content-Type':'text/html; charset=utf-8'}}));
  await c.addAll(FILES.map(f=>new Request(f,{cache:'no-cache'})));
})()));
// 同一個 github.io 網域可能有別的專案，只清自己的舊版
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n.startsWith(PREFIX)&&n!==NAME).map(n=>caches.delete(n))))));
self.addEventListener('message',e=>{if(e.data==='apply')self.skipWaiting()});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const u=new URL(e.request.url);u.search='';u.hash='';
  const page=u.href===ROOT||u.href===ROOT+'index.html';
  if(!page&&!FILES.some(f=>u.href===ROOT+f))return;
  e.respondWith(caches.open(NAME).then(c=>c.match(page?ROOT:u.href)).then(r=>r||fetch(e.request)));
});
