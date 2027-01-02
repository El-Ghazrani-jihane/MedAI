// No network requests: browser geolocation and optional, explicit map URLs.
export function hasCoordinates(value) {
  return Number.isFinite(value?.latitude) && Math.abs(value.latitude) <= 90 &&
    Number.isFinite(value?.longitude) && Math.abs(value.longitude) <= 180
}

export function gpsError(code) {
  return code === 1 ? 'permission' : code === 3 ? 'timeout' : 'unavailable'
}

export function locateDevice({geolocation, secure, onStatus, onPosition}) {
  let active = true
  const cancel = () => { active = false }
  if (!secure) { onStatus('insecure'); return cancel }
  if (!geolocation) { onStatus('unsupported'); return cancel }
  onStatus('waiting')
  const attempt = (precise) => {
    if (!active) return
    try {
      geolocation.getCurrentPosition(({coords}) => {
        if (!active) return
        if (!hasCoordinates(coords)) { onStatus('unavailable'); return }
        active = false
        onPosition({latitude: coords.latitude, longitude: coords.longitude,
          accuracy: Number.isFinite(coords.accuracy) && coords.accuracy >= 0 ? coords.accuracy : null})
      }, error => {
        if (!active) return
        if (!precise && (error?.code === 2 || error?.code === 3)) {
          onStatus('retrying'); attempt(true); return
        }
        active = false
        onStatus(gpsError(error?.code))
      }, {enableHighAccuracy: precise, timeout: precise ? 18000 : 10000, maximumAge: 0})
    } catch { if (active) { active = false; onStatus('unavailable') } }
  }
  attempt(false)
  return cancel
}

// A broad map of the project's region is only a browsing area, not a device position.
export function mapUrl(position) {
  const valid = hasCoordinates(position)
  const params = new URLSearchParams({layer:'mapnik'})
  if (valid) {
    const {latitude: lat, longitude: lon} = position
    const radius = Math.min(0.2, Math.max(0.005, (position.accuracy_m || 0) / 111000 * 2))
    const y = Math.max(-85, Math.min(85, lat))
    const dx = Math.min(1, radius / Math.max(0.2, Math.cos(y * Math.PI / 180)))
    params.set('bbox', [Math.max(-180,lon-dx),Math.max(-85,y-radius),Math.min(180,lon+dx),Math.min(85,y+radius)].join(','))
    params.set('marker', `${lat},${lon}`)
  } else params.set('bbox', '-12,27,-0.8,36.3')
  return `https://www.openstreetmap.org/export/embed.html?${params}`
}

export function landmarkSearchUrl(landmark) {
  const value = typeof landmark === 'string' ? landmark.trim() : ''
  return value ? `https://www.openstreetmap.org/search?${new URLSearchParams({query:value})}` : null
}
