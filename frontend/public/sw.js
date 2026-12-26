// Migration only: retire the old shell cache and worker.
// The application needs the local API, so do not serve an obsolete offline UI.
self.addEventListener('install',event=>event.waitUntil(self.skipWaiting()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const key of await caches.keys())if(key.startsWith('medai-shell-'))await caches.delete(key);
  await self.clients.claim();
  await self.registration.unregister();
})()));
