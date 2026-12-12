var C='wird-player-v14';
var MIR='https://cdn.jsdelivr.net/gh/';
function mirrorOf(u){ var p=u.pathname.replace(/^\//,'').replace('/main/','@main/'); return MIR+p }
function timed(p,ms){ return new Promise(function(res,rej){ var t=setTimeout(function(){ rej(new Error('slow')) },ms); p.then(function(v){clearTimeout(t);res(v)},function(e){clearTimeout(t);rej(e)}) }) }
self.addEventListener('install',function(e){self.skipWaiting();e.waitUntil(caches.open(C).then(function(c){return c.addAll(['./','./index.html','./manifest.webmanifest','./plan.json','./weeks.json']).catch(function(){})}))});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(x){return x!==C&&x.indexOf('wird-player-')===0}).map(function(x){return caches.delete(x)}))}).then(function(){return self.clients.claim()}))});
self.addEventListener('message',function(e){if(e.data==='skip'){self.skipWaiting()}});
self.addEventListener('fetch',function(e){
  if(e.request.method!=='GET')return;
  var u=new URL(e.request.url);
  if(u.hostname==='raw.githubusercontent.com'){
    var rng=e.request.headers.get('Range');
    e.respondWith(timed(fetch(e.request),10000).catch(function(){ return fetch(mirrorOf(u), rng?{headers:{Range:rng}}:{}) }));
    return;
  }
  if(u.origin!==location.origin)return;
  if(u.pathname.indexOf('/media/')>-1)return;
  e.respondWith(fetch(e.request,{cache:'no-store'}).then(function(r){
    if(r&&r.ok){var cp=r.clone();caches.open(C).then(function(c){c.put(e.request,cp)})}
    return r;
  }).catch(function(){return caches.match(e.request,{ignoreSearch:true}).then(function(r){return r||caches.match('./index.html')})}));
});
