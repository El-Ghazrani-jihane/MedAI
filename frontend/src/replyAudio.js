// Ne sélectionne jamais le service vocal distant ni la voix implicite du navigateur.
export function localVoice(voices, language) {
  const prefix = language === 'fr' ? 'fr' : 'ar'
  const preferred = language === 'fr' ? 'fr-fr' : language === 'darija' ? 'ar-ma' : 'ar'
  const candidates = voices.filter(voice => voice.localService === true && voice.lang.toLowerCase().split('-')[0] === prefix)
  return candidates.find(voice => voice.lang.toLowerCase() === preferred) || candidates.find(voice => voice.default) || candidates[0] || null
}

export function localUtterance(message, language, voice) {
  if (!voice || voice.localService !== true || voice.lang.toLowerCase().split('-')[0] !== (language === 'fr' ? 'fr' : 'ar')) return null
  const utterance = new SpeechSynthesisUtterance(message)
  utterance.voice = voice
  utterance.lang = voice.lang
  utterance.rate = .88
  utterance.pitch = 1
  return utterance
}
