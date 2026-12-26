import { useEffect, useRef, useState } from 'react'
import './App.css'

const labels = {
  fr: { title:'Assistance d’urgence', sub:'Prototype académique · aucun diagnostic', call:'Appelez les secours maintenant', loud:'Activez le haut-parleur et suivez le régulateur.', start:'Ouvrir une session', language:'Langue', situation:'Quel type de situation observez-vous ?', input:'Décrivez ce que vous observez…', send:'Envoyer', victim:'Victime', adult:'Adulte', child:'Enfant', baby:'Nourrisson', unknown:'Inconnu', conscious:'Répond ?', breathing:'Respire normalement ?', yes:'Oui', no:'Non', situationNote:'Informations déclarées', save:'Enregistrer', gps:'Ma position GPS', landmark:'Repère ou adresse', report:'Bilan secouriste', copy:'Copier le bilan', finish:'Terminer la session', confirmCall:'Appel effectué', repeat:'Répéter', unavailable:'Service indisponible. Utilisez les numéros ci-dessus.', microphone:'Enregistrer la voix', stop:'Arrêter', voiceNote:'Vérifiez la transcription avant envoi.', suggestion:'Scénario proposé — confirmez votre choix', blocked:'Aucun protocole approuvé pour cette situation. Contactez les secours.', callDone:'Appel déclaré', waiting:'Traitement…', situations:['Arrêt cardiaque','Étouffement','Hémorragie','Brûlure','Inconscience','AVC'] },
  ar: { title:'المساعدة في الطوارئ', sub:'نموذج أكاديمي · لا يقدم تشخيصًا', call:'اتصل بالطوارئ الآن', loud:'شغّل مكبر الصوت واتبع تعليمات المجيب.', start:'بدء جلسة', language:'اللغة', situation:'ما الحالة التي تلاحظها؟', input:'صف ما تلاحظه…', send:'إرسال', victim:'المصاب', adult:'بالغ', child:'طفل', baby:'رضيع', unknown:'غير معروف', conscious:'هل يستجيب؟', breathing:'هل يتنفس طبيعيًا؟', yes:'نعم', no:'لا', situationNote:'المعلومات المبلغ عنها', save:'حفظ', gps:'موقعي', landmark:'علامة أو عنوان', report:'ملخص الحالة', copy:'نسخ الملخص', finish:'إنهاء الجلسة', confirmCall:'تم الاتصال', repeat:'إعادة', unavailable:'الخدمة غير متاحة. اتصل بالطوارئ.', microphone:'تسجيل الصوت', stop:'إيقاف', voiceNote:'تحقق من النص قبل الإرسال.', suggestion:'الحالة المقترحة — أكّد اختيارك', blocked:'لا توجد بطاقة معتمدة لهذه الحالة. اتصل بالطوارئ.', callDone:'تم الإبلاغ عن الاتصال', waiting:'جارٍ المعالجة…', situations:['توقف القلب','اختناق','نزيف','حروق','فقدان الوعي','سكتة دماغية'] },
  darija: { title:'المساعدة فحالة طارئة', sub:'نموذج جامعي · ماشي تشخيص', call:'عيط للطوارئ دابا', loud:'دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.', start:'بدا الجلسة', language:'اللغة', situation:'شنو الحالة اللي كتشوف؟', input:'وصف لينا شنو كتشوف…', send:'صيفط', victim:'المصاب', adult:'كبير', child:'طفل', baby:'رضيع', unknown:'ما عارفش', conscious:'كيجاوب؟', breathing:'كيتنفس عادي؟', yes:'آه', no:'لا', situationNote:'المعلومات اللي قلتي', save:'سجل', gps:'الموقع ديالي', landmark:'علامة ولا عنوان', report:'ملخص الحالة', copy:'نسخ الملخص', finish:'سالي الجلسة', confirmCall:'عيطت', repeat:'عاود', unavailable:'الخدمة ما خداماش. عيط للطوارئ.', microphone:'سجل الصوت', stop:'حبس', voiceNote:'راجع الكتابة قبل ما تصيفط.', suggestion:'الحالة المقترحة — أكد الاختيار ديالك', blocked:'ما كايناش بطاقة مصادق عليها. عيط للطوارئ.', callDone:'العيطة تسجلات', waiting:'تسنى…', situations:['القلب وقف','شرق','الدم بزاف','تحرق','ما واعيش','جلطة'] },
}
const ids=['arret_cardiaque','etouffement','hemorragie','brulure','inconscience','avc']
const emergency = [{number:'141',fr:'SAMU',ar:'الإسعاف الطبي',darija:'SAMU'}, {number:'15',fr:'Protection civile',ar:'الوقاية المدنية',darija:'الوقاية المدنية'}, {number:'112',fr:'Urgence mobile',ar:'طوارئ الهاتف المحمول',darija:'طوارئ الهاتف'}]

function App(){
  const [lang,setLang]=useState('fr')
  const [s,setS]=useState(null)
  const [token,setToken]=useState('')
  const [text,setText]=useState('')
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [report,setReport]=useState(null)
  const [obs,setObs]=useState({victim:'inconnu',consciousness:'inconnu',breathing_normal:'inconnu',circumstances:''})
  const [landmark,setLandmark]=useState('')
  const [recording,setRecording]=useState(false)
  const recorder=useRef(null), timer=useRef(null), stream=useRef(null)
  const t=labels[lang]
  const [metronome,setMetronome]=useState(false)
  const audioContext=useRef(null)
  const audioUrl=useRef(null)
  const approvedPlayer=useRef(null)
  useEffect(()=>{
    if(!metronome||!s?.protocol?.metronome_bpm||!audioContext.current)return
    const ctx=audioContext.current
    const beat=()=>{if(ctx.state!=='running')return;const oscillator=ctx.createOscillator(), gain=ctx.createGain();oscillator.frequency.value=700;gain.gain.setValueAtTime(.08,ctx.currentTime);gain.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+.07);oscillator.connect(gain).connect(ctx.destination);oscillator.start();oscillator.stop(ctx.currentTime+.075)}
    beat();const id=setInterval(beat,60000/s.protocol.metronome_bpm)
    return ()=>clearInterval(id)
  },[metronome,s?.protocol?.metronome_bpm,s?.protocol?.step_id])
  useEffect(()=>()=>{if(audioUrl.current)URL.revokeObjectURL(audioUrl.current);approvedPlayer.current?.pause();audioContext.current?.close().catch(()=>{})},[])
  function clearApprovedPlayback(){setMetronome(false);approvedPlayer.current?.pause();if(audioUrl.current){URL.revokeObjectURL(audioUrl.current);audioUrl.current=null}}
  async function playApproved(){await perform(async()=>{const response=await fetch('/v1/sessions/'+s.session_id+'/audio',{headers:{Authorization:'Bearer '+token},cache:'no-store'});if(!response.ok)throw Error();if(audioUrl.current)URL.revokeObjectURL(audioUrl.current);audioUrl.current=URL.createObjectURL(await response.blob());approvedPlayer.current?.pause();approvedPlayer.current=new Audio(audioUrl.current);await approvedPlayer.current.play()})}
  async function toggleMetronome(){if(metronome){setMetronome(false);return}try{audioContext.current??=new AudioContext();await audioContext.current.resume();setMetronome(true)}catch{setError(t.unavailable)}}
  function reportText(r){return [t.report, '—', t.situation+': '+(r.scenario_reported?t.situations[ids.indexOf(r.scenario_reported)]:t.unknown), t.victim+': '+({adulte:t.adult,enfant:t.child,nourrisson:t.baby,inconnu:t.unknown}[r.victim]||t.unknown), t.conscious+': '+({oui:t.yes,non:t.no,inconnu:t.unknown}[r.consciousness_reported]), t.breathing+': '+({oui:t.yes,non:t.no,inconnu:t.unknown}[r.breathing_normal_reported]), t.confirmCall+': '+(r.call_confirmed?t.yes:t.no), t.landmark+': '+(r.location_reported?.landmark||t.unknown), 'GPS: '+(r.location_reported?.latitude!=null?r.location_reported.latitude+', '+r.location_reported.longitude:t.unknown), r.circumstances_reported, 'UTC: '+r.started_at].filter(Boolean).join('\n')}

  useEffect(()=>()=>{clearTimeout(timer.current);stream.current?.getTracks().forEach(track=>track.stop())},[])
  useEffect(()=>{
    const offline=()=>{setMetronome(false);approvedPlayer.current?.pause();setS(prev=>prev?{...prev,protocol:null,choices:[],mode:'blocked',message:labels[prev.language].unavailable}:null);setError(t.unavailable)}
    window.addEventListener('offline',offline)
    return ()=>window.removeEventListener('offline',offline)
  },[t.unavailable])
  async function request(path,method='GET',body=null,secret=token){
    const headers=secret?{Authorization:'Bearer '+secret}:{}
    if(body && !(body instanceof FormData))headers['Content-Type']='application/json'
    const r=await fetch('/v1'+path,{method,headers,body:body instanceof FormData?body:body?JSON.stringify(body):undefined,cache:'no-store'})
    if(!r.ok)throw Error(r.status===409?'revision':t.unavailable)
    return r.status===204?null:r.json()
  }
  async function perform(fn){
    if(busy)return
    setBusy(true);setError('')
    try{await fn()}catch(e){setError(e.message==='revision'?'Session modifiée. Actualisez le bilan avant de réessayer.':t.unavailable);if(e.message==='revision'&&s){try{setS(await request('/sessions/'+s.session_id))}catch{}} else if(s){clearApprovedPlayback();setS(prev=>({...prev,protocol:null,choices:[],mode:'blocked',message:t.unavailable}))}}
    finally{setBusy(false)}
  }
  async function start(){
    await perform(async()=>{const data=await request('/sessions','POST',{language:lang},'');setToken(data.token);setS(data);setReport(null);setObs({victim:'inconnu',consciousness:'inconnu',breathing_normal:'inconnu',circumstances:''})})
  }
  async function turn(kind,value=''){
    if(!s)return
    clearApprovedPlayback()
    await perform(async()=>{const data=await request('/sessions/'+s.session_id+'/messages','POST',{kind,value,revision:s.revision});setS(data);if(kind==='text')setText('');setReport(null)})
  }
  async function saveObs(){
    clearApprovedPlayback()
    await perform(async()=>{await request('/sessions/'+s.session_id+'/observations','POST',{...obs,revision:s.revision});setS(await request('/sessions/'+s.session_id));setReport(null)})
  }
  async function savePosition(coords=null){
    await perform(async()=>{const data=await request('/sessions/'+s.session_id+'/position','POST',{...(coords?{latitude:coords.latitude,longitude:coords.longitude,accuracy_m:coords.accuracy}:s.location?.latitude!=null?{latitude:s.location.latitude,longitude:s.location.longitude,accuracy_m:s.location.accuracy_m}:{}),landmark,revision:s.revision});setS(prev=>({...prev,...data}));setReport(null)})
  }
  function gps(){if(!navigator.geolocation){setError(t.unavailable);return}navigator.geolocation.getCurrentPosition(p=>savePosition(p.coords),()=>setError(t.unavailable),{enableHighAccuracy:true,timeout:8000,maximumAge:0})}
  async function voice(){
    if(recording){recorder.current?.stop();return}
    try{
      if(!navigator.mediaDevices||!window.MediaRecorder)throw Error()
      stream.current=await navigator.mediaDevices.getUserMedia({audio:true})
      const media=new MediaRecorder(stream.current), parts=[]
      recorder.current=media
      media.ondataavailable=e=>{if(e.data.size)parts.push(e.data)}
      media.onstop=()=>{clearTimeout(timer.current);stream.current?.getTracks().forEach(track=>track.stop());setRecording(false);const form=new FormData();form.append('audio',new Blob(parts,{type:media.mimeType||'audio/webm'}),'recording');perform(async()=>{const result=await request('/sessions/'+s.session_id+'/transcribe','POST',form);setText(result.text)})}
      media.start();setRecording(true);timer.current=setTimeout(()=>{if(media.state==='recording')media.stop()},20000)
    }catch{stream.current?.getTracks().forEach(track=>track.stop());setError(t.unavailable)}
  }
  async function close(){clearApprovedPlayback();await perform(async()=>{await request('/sessions/'+s.session_id,'DELETE');setS(null);setToken('');setReport(null);setText('');setLandmark('')})}
  return <div className="shell" dir={lang==='fr'?'ltr':'rtl'} lang={lang==='fr'?'fr':'ar'}>
    <header><div className="brand"><span className="brand-mark" aria-hidden="true">✚</span><div><strong>MedAI</strong><small>{t.sub}</small></div></div><label className="language">{t.language}<select value={lang} onChange={e=>setLang(e.target.value)} disabled={!!s||busy}><option value="fr">Français</option><option value="ar">العربية</option><option value="darija">الدارجة</option></select></label></header>
    <main>
      <section className="intro"><h1>{t.title}</h1><p>{t.sub}</p></section>
      <section className="emergency" aria-label={t.call}><div className="emergency-heading"><span aria-hidden="true">!</span><div><h2>{t.call}</h2><p>{t.loud}</p></div></div><div className="numbers">{emergency.map(e=><a key={e.number} href={'tel:'+e.number}><strong>{e.number}</strong><small>{e[lang]}</small></a>)}</div>{s&&<button className="call-confirm" disabled={busy||s.call_confirmed} onClick={()=>turn('call_confirm')}>{s.call_confirmed?'✓ '+t.callDone:t.confirmCall}</button>}</section>
      {error&&<p className="error" role="alert">{error}</p>}
      {!s?<section className="panel welcome"><button className="primary" disabled={busy} onClick={start}>{busy?t.waiting:t.start}</button></section>:<>
      <section className="panel chat" aria-label={t.situation}>
        <div className="panel-top"><h2>{t.situation}</h2><span className={'state '+s.mode}>{s.protocol?'Fiche '+s.protocol.version:'Prototype'}</span></div>
        <div className="message" aria-live="polite">{s.message}</div>
        {s.scenario&&!s.scenario_confirmed&&<p className="suggestion">{t.suggestion}: <strong>{t.situations[ids.indexOf(s.scenario)]}</strong></p>}
        <div className="scenario-grid">{(s.scenario_options||ids.map((id,i)=>({id,label:t.situations[i]}))).map((o,i)=><button className={s.scenario===o.id?'scenario selected':'scenario'} key={o.id} disabled={busy||recording} onClick={()=>turn('scenario',o.id)}><span className="scenario-icon" aria-hidden="true">{['♡','◉','●','♨','◔','◎'][i]}</span>{o.label}</button>)}</div>
        {s.protocol&&<div className="step"><small>{s.protocol.fiche_id} · {s.protocol.version} · {s.protocol.step_id}</small><div className="choices">{s.choices.map(c=><button key={c.id} disabled={busy||recording} className="primary" onClick={()=>turn('answer',c.id)}>{c.label}</button>)}<button className="secondary" disabled={busy||recording} onClick={()=>turn('repeat')}>{t.repeat}</button>{s.protocol.has_audio&&<button className="secondary" disabled={busy} onClick={playApproved}>🔊 Audio</button>}{s.protocol.metronome_bpm&&<button className="secondary" onClick={toggleMetronome}>{metronome?'■':'▶'} Métronome</button>}</div></div>}
        <form className="composer" onSubmit={e=>{e.preventDefault();if(text.trim())turn('text',text)}}><textarea aria-label={t.input} placeholder={t.input} maxLength={1000} value={text} onChange={e=>setText(e.target.value)} disabled={busy||recording}/><div><button type="button" className="secondary" disabled={busy} onClick={voice}>{recording?t.stop:'🎙 '+t.microphone}</button><button className="primary" disabled={busy||recording||!text.trim()}>{busy?t.waiting:t.send}</button></div></form><small className="muted">{t.voiceNote}</small>
      </section>
      <section className="panel"><h2>{t.situationNote}</h2><div className="fields"><label>{t.victim}<select value={obs.victim} onChange={e=>setObs({...obs,victim:e.target.value})}>{[['inconnu',t.unknown],['adulte',t.adult],['enfant',t.child],['nourrisson',t.baby]].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>{[['consciousness',t.conscious],['breathing_normal',t.breathing]].map(([key,label])=><label key={key}>{label}<select value={obs[key]} onChange={e=>setObs({...obs,[key]:e.target.value})}><option value="inconnu">{t.unknown}</option><option value="oui">{t.yes}</option><option value="non">{t.no}</option></select></label>)}</div><label>{t.input}<input value={obs.circumstances} maxLength={250} onChange={e=>setObs({...obs,circumstances:e.target.value})}/></label><button className="secondary" disabled={busy||recording} onClick={saveObs}>{t.save}</button></section>
      <section className="panel"><div className="panel-top"><h2>{t.gps}</h2><button className="secondary" disabled={busy||recording} onClick={gps}>{t.gps}</button></div>{s.location&&<p className="position">{s.location.latitude!=null?Number(s.location.latitude).toFixed(5)+', '+Number(s.location.longitude).toFixed(5):''} {s.location.landmark}</p>}<form className="position-form" onSubmit={e=>{e.preventDefault();savePosition()}}><input aria-label={t.landmark} placeholder={t.landmark} value={landmark} maxLength={250} onChange={e=>setLandmark(e.target.value)}/><button className="secondary" disabled={busy||recording||!landmark.trim()}>{t.save}</button></form></section>
      <section className="panel"><div className="panel-top"><h2>{t.report}</h2><button className="secondary" disabled={busy||recording} onClick={()=>perform(async()=>setReport(await request('/sessions/'+s.session_id+'/bilan')))}>{t.report}</button></div>{report&&<><pre>{reportText(report)}</pre><button className="secondary" onClick={()=>navigator.clipboard.writeText(reportText(report)).catch(()=>setError(t.unavailable))}>{t.copy}</button></>}</section>
      <button className="finish" onClick={close} disabled={busy||recording}>{t.finish}</button>
      </>}
    </main><footer>MedAI · ENSA Tanger</footer>
  </div>
}
export default App
