import { useState } from 'react'
import { hasCoordinates, mapUrl, landmarkSearchUrl } from './location.js'

const copy = {
  fr: {
    waiting:'Recherche de la position…', retrying:'Recherche plus précise en cours…', permission:'Localisation refusée. Autorisez-la dans les paramètres du navigateur et de votre appareil, puis réessayez.', timeout:'La localisation prend trop de temps. Réessayez ou indiquez un repère.', unavailable:'L’appareil ne fournit pas de position. Activez sa localisation ou indiquez un repère.', insecure:'La localisation nécessite HTTPS ou localhost (127.0.0.1).', unsupported:'Ce navigateur ne fournit pas de géolocalisation.',
    saved:'Position de l’appareil enregistrée', accuracy:'Précision estimée', map:'Afficher la carte', hide:'Masquer la carte', mapNotice:'Carte externe OpenStreetMap : l’affichage nécessite Internet et transmet les coordonnées affichées, si disponibles, au service cartographique. Facultatif.', mapGeneric:'Carte générale : votre position n’est pas connue. Aucun marqueur personnel.', mapPosition:'Position de l’appareil, à vérifier sur la carte.', search:'Rechercher ce repère sur la carte', searchNotice:'Cette recherche transmet le repère à OpenStreetMap dans un autre onglet. Elle ne valide pas automatiquement une localisation.', mapTitle:'Carte de localisation OpenStreetMap',
  },
  ar: {
    waiting:'جارٍ تحديد الموقع…', retrying:'جارٍ البحث بدقة أعلى…', permission:'تم رفض إذن الموقع. اسمح به في إعدادات المتصفح والجهاز ثم حاول مجددًا.', timeout:'استغرق تحديد الموقع وقتًا طويلًا. حاول مجددًا أو اذكر علامة قريبة.', unavailable:'تعذر تحديد موقع الجهاز. فعّل الموقع أو اذكر علامة قريبة.', insecure:'تحديد الموقع يتطلب HTTPS أو localhost (127.0.0.1).', unsupported:'المتصفح لا يدعم تحديد الموقع.',
    saved:'تم حفظ موقع الجهاز', accuracy:'الدقة المقدرة', map:'عرض الخريطة', hide:'إخفاء الخريطة', mapNotice:'خريطة OpenStreetMap خارجية: تتطلب الإنترنت وترسل الإحداثيات المعروضة إن توفرت. اختيارية.', mapGeneric:'خريطة عامة: موقعك غير معروف، لا توجد علامة شخصية.', mapPosition:'موقع الجهاز، تحقق منه على الخريطة.', search:'البحث عن العلامة على الخريطة', searchNotice:'يرسل هذا البحث العلامة إلى OpenStreetMap في تبويب آخر ولا يؤكد موقعك تلقائياً.', mapTitle:'خريطة الموقع OpenStreetMap',
  },
  darija: {
    waiting:'كنقلبو على الموقع…', retrying:'كنقلبو بدقة أكثر…', permission:'الموقع ما مسموحش. سمح بيه فإعدادات المتصفح والجهاز وعاود جرب.', timeout:'الموقع تعطل. عاود جرب ولا كتب علامة قريبة.', unavailable:'الجهاز ما قدرش يحدد الموقع. شعل الموقع ولا كتب علامة قريبة.', insecure:'خاص HTTPS ولا localhost (127.0.0.1) باش يخدم الموقع.', unsupported:'هاد المتصفح ما كيدعمش الموقع.',
    saved:'تسجل موقع الجهاز', accuracy:'الدقة التقريبية', map:'شوف الخريطة', hide:'خبي الخريطة', mapNotice:'خريطة OpenStreetMap خارجية: خاص الإنترنت وكتصيفط الإحداثيات المعروضة إلا كانت. اختيارية.', mapGeneric:'خريطة عامة: الموقع ديالك ما معروفش وما كايناش علامة شخصية.', mapPosition:'موقع الجهاز، تأكد منو ف الخريطة.', search:'قلب على هاد العلامة ف الخريطة', searchNotice:'هاد البحث كيصيفط العلامة لـ OpenStreetMap فنافذة أخرى وما كيأكدش الموقع بوحدو.', mapTitle:'خريطة الموقع OpenStreetMap',
  },
}

export default function LocationPanel({lang,t,locateLabel,location,landmark,onLandmark,onSave,onLocate,status,disabled}) {
  const l = copy[lang] || copy.fr
  const located = hasCoordinates(location)
  const searching = status === 'waiting' || status === 'retrying'
  const currentUrl = mapUrl(location)
  const search = landmarkSearchUrl(landmark)
  return <section className="panel location-panel">
    <div className="panel-top"><h2>{t.gps}</h2><button type="button" className="secondary" disabled={disabled||searching} onClick={onLocate}>{locateLabel}</button></div>
    {located && <div className="location-result"><span className="location-result-title">{l.saved}</span><span className="location-coordinates" dir="ltr">{location.latitude.toFixed(5)}, {location.longitude.toFixed(5)}</span>{Number.isFinite(location.accuracy_m)&&<small>{l.accuracy} : ± {Math.round(location.accuracy_m)} m</small>}</div>}
    {status && l[status] && <small className="muted" role="status">{l[status]}</small>}
    <form className="position-form" onSubmit={e=>{e.preventDefault();onSave()}}><input aria-label={t.landmark} placeholder={t.landmark} value={landmark} maxLength={250} onChange={e=>onLandmark(e.target.value)}/><button className="secondary" disabled={disabled||!landmark.trim()}>{t.save}</button></form>
    {location?.landmark && <small className="muted">{t.landmark} : {location.landmark}</small>}
    <div className="location-map">
      <p className="muted location-map-privacy">{l.mapNotice}</p>
      <MapPreview key={currentUrl} currentUrl={currentUrl} located={located} l={l}/>
      {search&&<><a className="location-search" href={search} target="_blank" rel="noopener noreferrer">{l.search} ↗</a><small className="muted">{l.searchNotice}</small></>}
    </div>
  </section>
}

// Changing the position unmounts the old map and requires renewed consent.
function MapPreview({currentUrl,located,l}) {
  const [open,setOpen] = useState(false)
  return <>
      <button type="button" className="secondary location-map-toggle" onClick={()=>setOpen(value=>!value)} aria-expanded={open}>
        <span aria-hidden="true" className="location-map-icon">⌖</span> {open?l.hide:l.map}
      </button>
      {open && <div className="location-map-frame"><iframe title={l.mapTitle} src={currentUrl} referrerPolicy="no-referrer" sandbox="allow-scripts allow-same-origin" loading="lazy"/><small>{located?l.mapPosition:l.mapGeneric}</small><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap contributors</a></div>}
  </>
}
