var C='wird-player-v2',F=['./','./index.html','./manifest.webmanifest','./wird.html','./plan.html','./surahs.html','./surahs-pdf.html'];
self.addEventListener('install',function(e){e.waitUntil(caches.open(C).then(function(c){return Promise.all(F.map(function(u){return c.add(u).catch(function(){})}))}).then(function(){return self.skipWaiting()}))});
self.addEventListener('activate',function(e){e.waitUntil(caches.keys().then(function(k){return Promise.all(k.filter(function(x){return x!==C&&x.indexOf('wird-player-')===0}).map(function(x){return caches.delete(x)}))}).then(function(){return self.clients.claim()}))});
self.addEventListener('fetch',function(e){
  if(e.request.method!=='GET')return;
  if(new URL(e.request.url).origin!==location.origin)return;
  if(e.request.url.indexOf('/time-audio/')>-1)return;
  e.respondWith(fetch(e.request,{cache:'no-store'}).then(function(r){
    if(r&&r.ok&&new URL(e.request.url).origin===location.origin){var cp=r.clone();caches.open(C).then(function(c){c.put(e.request,cp)})}
    return r;
  }).catch(function(){return caches.match(e.request,{ignoreSearch:true}).then(function(r){return r||caches.match('./index.html')})}));
});
