import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import Training from './Training.jsx'

// Les paramètres de campagne ne participent pas au fonctionnement de MedAI.
const url = new URL(window.location.href)
const before = url.search
for (const key of [...url.searchParams.keys()]) {
  if (key.startsWith('utm_') || (key === 'v' && /^\d+\.\d+\.\d+$/.test(url.searchParams.get(key)))) url.searchParams.delete(key)
}
if (before !== url.search) window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash)

createRoot(document.getElementById('root')).render(
  <StrictMode>
    {url.pathname.replace(/\/$/, "") === "/formation" ? <Training /> : <App />}
  </StrictMode>,
)

// Retire earlier MedAI workers on existing installations. Do not cache API
// responses or a shell that could hide newer account and safety features.
if ('serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(async registrations => {
    for (const registration of registrations) {
      const worker = registration.active || registration.waiting || registration.installing
      if (worker && new URL(worker.scriptURL).pathname === '/sw.js') await registration.unregister()
    }
    if ('caches' in window) {
      for (const key of await caches.keys()) if (key.startsWith('medai-shell-')) await caches.delete(key)
    }
  }).catch(() => {})
}
