// One-time retirement for browsers with the original KezekAI service worker.
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', event => event.waitUntil((async()=>{
 await caches.delete('kezekai-shell-v1')
 await self.registration.unregister()
})()))
