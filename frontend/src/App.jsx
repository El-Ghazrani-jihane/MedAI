import { useEffect, useRef, useState } from 'react'
import './App.css'
import Accounts, { accountLabels, accountRequest, accountAuthHeaders } from './Accounts.jsx'
import Sidebar, { sidebarLabels } from './Sidebar.jsx'

const labels = {
  fr: { title:'Assistance d’urgence', sub:'Prototype académique · aucun diagnostic', call:'Appelez les secours maintenant', loud:'Activez le haut-parleur et suivez le régulateur.', start:'Ouvrir une session', language:'Langue', situation:'Quel type de situation observez-vous ?', input:'Décrivez ce que vous observez…', send:'Envoyer', victim:'Victime', adult:'Adulte', child:'Enfant', baby:'Nourrisson', unknown:'Inconnu', conscious:'Répond ?', breathing:'Respire normalement ?', yes:'Oui', no:'Non', situationNote:'Informations déclarées', save:'Enregistrer', gps:'Ma position GPS', landmark:'Repère ou adresse', report:'Bilan secouriste', copy:'Copier le bilan', finish:'Terminer la session', confirmCall:'Appel effectué', repeat:'Répéter', unavailable:'Service indisponible. Utilisez les numéros ci-dessus.', microphone:'Enregistrer la voix', stop:'Arrêter', voiceNote:'Parlez : la transcription est envoyée au dialogue. Confirmez les observations à la voix ou au clavier.', suggestion:'Scénario proposé — confirmez votre choix', blocked:'Aucun protocole approuvé pour cette situation. Contactez les secours.', callDone:'Appel déclaré', waiting:'Traitement…', situations:['Arrêt cardiaque','Étouffement','Hémorragie','Brûlure','Inconscience','AVC'] },
  ar: { title:'المساعدة في الطوارئ', sub:'نموذج أكاديمي · لا يقدم تشخيصًا', call:'اتصل بالطوارئ الآن', loud:'شغّل مكبر الصوت واتبع تعليمات المجيب.', start:'بدء جلسة', language:'اللغة', situation:'ما الحالة التي تلاحظها؟', input:'صف ما تلاحظه…', send:'إرسال', victim:'المصاب', adult:'بالغ', child:'طفل', baby:'رضيع', unknown:'غير معروف', conscious:'هل يستجيب؟', breathing:'هل يتنفس طبيعيًا؟', yes:'نعم', no:'لا', situationNote:'المعلومات المبلغ عنها', save:'حفظ', gps:'موقعي', landmark:'علامة أو عنوان', report:'ملخص الحالة', copy:'نسخ الملخص', finish:'إنهاء الجلسة', confirmCall:'تم الاتصال', repeat:'إعادة', unavailable:'الخدمة غير متاحة. اتصل بالطوارئ.', microphone:'تسجيل الصوت', stop:'إيقاف', voiceNote:'يُرسل كلامك تلقائيًا. أكّد الملاحظات بالصوت أو الكتابة.', suggestion:'الحالة المقترحة — أكّد اختيارك', blocked:'لا توجد بطاقة معتمدة لهذه الحالة. اتصل بالطوارئ.', callDone:'تم الإبلاغ عن الاتصال', waiting:'جارٍ المعالجة…', situations:['توقف القلب','اختناق','نزيف','حروق','فقدان الوعي','سكتة دماغية'] },
  darija: { title:'المساعدة فحالة طارئة', sub:'نموذج جامعي · ماشي تشخيص', call:'عيط للطوارئ دابا', loud:'دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.', start:'بدا الجلسة', language:'اللغة', situation:'شنو الحالة اللي كتشوف؟', input:'وصف لينا شنو كتشوف…', send:'صيفط', victim:'المصاب', adult:'كبير', child:'طفل', baby:'رضيع', unknown:'ما عارفش', conscious:'كيجاوب؟', breathing:'كيتنفس عادي؟', yes:'آه', no:'لا', situationNote:'المعلومات اللي قلتي', save:'سجل', gps:'الموقع ديالي', landmark:'علامة ولا عنوان', report:'ملخص الحالة', copy:'نسخ الملخص', finish:'سالي الجلسة', confirmCall:'عيطت', repeat:'عاود', unavailable:'الخدمة ما خداماش. عيط للطوارئ.', microphone:'سجل الصوت', stop:'حبس', voiceNote:'الهضرة كتمشي للمحادثة. أكد المعلومات بالصوت ولا بالكتابة.', suggestion:'الحالة المقترحة — أكد الاختيار ديالك', blocked:'ما كايناش بطاقة مصادق عليها. عيط للطوارئ.', callDone:'العيطة تسجلات', waiting:'تسنى…', situations:['القلب وقف','شرق','الدم بزاف','تحرق','ما واعيش','جلطة'] },
}
const conversationLabels = {
  fr:{conversation:'Conversation',you:'Vous',assistant:'MedAI',hint:'Décrivez la situation, puis répondez aux questions. Les consignes proviennent uniquement de fiches approuvées.',voiceOff:'Reconnaissance vocale indisponible',history:'Ancienne étape — ne pas utiliser comme consigne actuelle',session:'Session active',actions:'Informations de la session',observationSaved:'Informations déclarées enregistrées',thinking:'MedAI analyse votre message…',end:'Le dialogue est effacé à la fin de la session.'},
  ar:{conversation:'المحادثة',you:'أنت',assistant:'MedAI',hint:'صف الحالة ثم أجب عن الأسئلة. التعليمات من بطاقات معتمدة فقط.',voiceOff:'التعرف على الصوت غير متاح',history:'خطوة سابقة — لا تستخدمها كتعليمات حالية',session:'جلسة نشطة',actions:'معلومات الجلسة',observationSaved:'تم حفظ المعلومات',thinking:'جارٍ تحليل الرسالة…',end:'تُمسح المحادثة عند انتهاء الجلسة.'},
  darija:{conversation:'المحادثة',you:'نتا',assistant:'MedAI',hint:'وصف الحالة وجاوب على الأسئلة. التعليمات غير من البطاقات المصادق عليها.',voiceOff:'الصوت ما متاحش',history:'مرحلة قديمة — ما تستعملهاش كتعليمات دابا',session:'جلسة خدامة',actions:'معلومات الجلسة',observationSaved:'تسجلات المعلومات',thinking:'كنحللو الرسالة…',end:'المحادثة كتتمسح منين كتسالي الجلسة.'},
}
const ids=['arret_cardiaque','etouffement','hemorragie','brulure','inconscience','avc']
const emergency = [{number:'141',fr:'SAMU',ar:'الإسعاف الطبي',darija:'SAMU'}, {number:'15',fr:'Protection civile',ar:'الوقاية المدنية',darija:'الوقاية المدنية'}, {number:'112',fr:'Urgence mobile',ar:'طوارئ الهاتف المحمول',darija:'طوارئ الهاتف'}]

function App(){
  const [lang,setLang]=useState('fr')
  const [account,setAccount]=useState(null)
  const [accountOpen,setAccountOpen]=useState(null)
  const [saveHistory,setSaveHistory]=useState(()=>{try{return localStorage.getItem('medai.archive.disabled')!=='1'}catch{return true}})
  const [archives,setArchives]=useState([]), [selectedArchive,setSelectedArchive]=useState(null), [sidebarOpen,setSidebarOpen]=useState(false), [accountBusy,setAccountBusy]=useState(false)
  const [sessionArchived,setSessionArchived]=useState(false)
  const [historyWarning,setHistoryWarning]=useState(false)
  const a=accountLabels(lang)
  useEffect(()=>{let live=true;accountRequest('/accounts/me').then(user=>{if(live)setAccount(user)}).catch(()=>{});return()=>{live=false}},[])
  const [s,setS]=useState(null)
  const [history,setHistory]=useState([])
  const [health,setHealth]=useState(null)
  const chatHistory=useRef(null), sending=useRef(false), sequence=useRef(0)
  const [token,setToken]=useState('')
  const [text,setText]=useState('')
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [report,setReport]=useState(null)
  const [obs,setObs]=useState({victim:'inconnu',consciousness:'inconnu',breathing_normal:'inconnu',circumstances:''})
  const [landmark,setLandmark]=useState('')
  const [recording,setRecording]=useState(false)
  const [pendingGps,setPendingGps]=useState(null), [gpsStatus,setGpsStatus]=useState(''), [audioNotice,setAudioNotice]=useState(false)
  const audioRequest=useRef(null), recordingLock=useRef(false)
  const local={fr:{listen:'Écouter la réponse',voiceEmpty:'Aucune parole détectée. Réessayez.',gpsWaiting:'Recherche de la position…',gpsDenied:'Position non disponible. Indiquez un repère.',audioFailed:'Appuyez sur Écouter pour entendre la réponse.',voiceStart:'Parler à MedAI',protocolNotice:'Prototype de secours — suivre le régulateur.'},ar:{listen:'استمع للإجابة',voiceEmpty:'لم يتم التعرف على كلام. حاول مجددًا.',gpsWaiting:'جارٍ تحديد الموقع…',gpsDenied:'الموقع غير متاح. اذكر علامة قريبة.',audioFailed:'اضغط للاستماع.',voiceStart:'تحدث إلى MedAI',protocolNotice:'نموذج أولي — اتبع المجيب.'},darija:{listen:'سمع الجواب',voiceEmpty:'ما تسمع حتى كلام. عاود جرب.',gpsWaiting:'كنقلبو على الموقع…',gpsDenied:'الموقع ما متاحش. قول علامة قريبة.',audioFailed:'ضغط باش تسمع الجواب.',voiceStart:'هضر مع MedAI',protocolNotice:'نموذج جامعي — تبع تعليمات المجيب.'}}[lang]
  const recorder=useRef(null), timer=useRef(null), stream=useRef(null)
  const t={...labels[lang],...conversationLabels[lang]}
  const nav=sidebarLabels(lang)
  function refreshArchives(){if(account)accountRequest('/history').then(setArchives).catch(()=>{});else setArchives([])}
  useEffect(()=>{let live=true;if(!account){setArchives([]);return}accountRequest('/history').then(items=>{if(live)setArchives(items)}).catch(()=>{});return()=>{live=false}},[account?.email,s?.revision,accountOpen])
  function preference(value){setSaveHistory(value);try{localStorage.setItem('medai.archive.disabled',value?'0':'1')}catch{}}
  function showHistory(id){setSelectedArchive(id);setAccountOpen('history');setSidebarOpen(false)}
  function openAccount(mode){setSelectedArchive(null);setAccountOpen(mode);setSidebarOpen(false)}
  async function logout(){if(accountBusy||busy||recording)return;setAccountBusy(true);setError('');try{await accountRequest('/accounts/logout','POST');setAccount(null);setAccountOpen(null);setSelectedArchive(null);setArchives([]);setSessionArchived(false);setHistoryWarning(false);setSidebarOpen(false)}catch{setError(a.unavailable)}finally{setAccountBusy(false)}}
  useEffect(()=>{const el=chatHistory.current;if(el)el.scrollTop=el.scrollHeight},[history,busy])
  useEffect(()=>{let active=true;const refresh=()=>fetch('/v1/health',{cache:'no-store'}).then(r=>r.ok?r.json():null).then(h=>{if(active)setHealth(h)}).catch(()=>{if(active)setHealth(null)});refresh();const interval=setInterval(refresh,30000);return()=>{active=false;clearInterval(interval)}},[])
  function append(role,content,protocol=null,responseMs=null){const id=++sequence.current;setHistory(old=>[...old,{id,role,content,protocol,responseMs}])}
  function received(data){setS(data);if(data.observations)setObs(data.observations);if(data.history_saved===false&&sessionArchived&&account){setHistoryWarning(true);setSessionArchived(false)}append('assistant',data.message,data.protocol,data.response_ms)}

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
  function clearApprovedPlayback(){audioRequest.current?.abort();setAudioNotice(false);setMetronome(false);approvedPlayer.current?.pause();if(audioUrl.current){URL.revokeObjectURL(audioUrl.current);audioUrl.current=null}}
  async function speakReply(data=s,secret=token){
    if(!data||!health?.tts_ready||data.protocol)return
    audioRequest.current?.abort()
    const control=new AbortController();audioRequest.current=control
    setAudioNotice(false)
    try{
      const response=await fetch('/v1/sessions/'+data.session_id+'/reply-audio?revision='+data.revision,{headers:{Authorization:'Bearer '+secret},cache:'no-store',signal:control.signal})
      if(!response.ok)throw Error()
      const blob=await response.blob()
      if(control.signal.aborted)return
      approvedPlayer.current?.pause()
      if(audioUrl.current)URL.revokeObjectURL(audioUrl.current)
      audioUrl.current=URL.createObjectURL(blob);approvedPlayer.current=new Audio(audioUrl.current)
      await approvedPlayer.current.play()
    }catch{if(!control.signal.aborted)setAudioNotice(true)}
  }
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
    const headers={'X-MedAI-Action':'1',...(secret?{Authorization:'Bearer '+secret}:path==='/sessions'&&body?.save_history?accountAuthHeaders():{})}
    if(body && !(body instanceof FormData))headers['Content-Type']='application/json'
    const r=await fetch('/v1'+path,{method,headers,body:body instanceof FormData?body:body?JSON.stringify(body):undefined,cache:'no-store'})
    if(!r.ok)throw Error(r.status===409?'revision':r.status===401&&path==='/sessions'?a.invalid:t.unavailable)
    return r.status===204?null:r.json()
  }
  async function perform(fn){
    if(sending.current)return
    sending.current=true;setBusy(true);setError('')
    try{await fn()}catch(e){setError(e.message==='revision'?'Session modifiée. Actualisez le bilan avant de réessayer.':e.message===a.invalid?a.invalid:t.unavailable);if(e.message==='revision'&&s){try{setS(await request('/sessions/'+s.session_id))}catch{}} else if(s){clearApprovedPlayback();setS(prev=>({...prev,protocol:null,choices:[],mode:'blocked',message:t.unavailable}))}}
    finally{sending.current=false;setBusy(false)}
  }
  async function start(initial='',recordVoice=false){
    if(sending.current)return
    let created=null
    await perform(async()=>{
      setHistoryWarning(false)
      const data=await request('/sessions','POST',{language:lang,save_history:!!account&&saveHistory},'')
      created=data;setSessionArchived(data.history_saved===true);if(account&&saveHistory&&!data.history_saved)setHistoryWarning(true);setToken(data.token);setHistory([]);received(data);setReport(null);setAccountOpen(null)
      if(initial.trim()){
        append('user',initial);setText('')
        try{received(await request('/sessions/'+data.session_id+'/messages','POST',{kind:'text',value:initial,revision:data.revision},data.token))}
        catch(e){append('assistant',t.unavailable);throw e}
      }
    })
    if(recordVoice&&created)await startRecording(created,created.token)
  }
  async function turn(kind,value=''){
    if(!s||sending.current||recordingLock.current)return
    clearApprovedPlayback()
    const spoken=kind==='scenario'?t.situations[ids.indexOf(value)]:kind==='answer'?s.choices.find(c=>c.id===value)?.label:kind==='call_confirm'?t.confirmCall:kind==='repeat'?t.repeat:value
    await perform(async()=>{
      append('user',spoken||value)
      if(kind==='text')setText('')
      try{
        const data=await request('/sessions/'+s.session_id+'/messages','POST',{kind,value,revision:s.revision})
        received(data);setReport(null)
      }catch(e){append('assistant',t.unavailable);throw e}
    })
  }
  async function saveObs(){
    clearApprovedPlayback()
    await perform(async()=>{const data=await request('/sessions/'+s.session_id+'/observations','POST',{...obs,revision:s.revision});append('user',t.observationSaved);received(data);setReport(null)})
  }
  async function savePosition(coords=null){
    await perform(async()=>{const data=await request('/sessions/'+s.session_id+'/position','POST',{...(coords?{latitude:coords.latitude,longitude:coords.longitude,accuracy_m:coords.accuracy}:s.location?.latitude!=null?{latitude:s.location.latitude,longitude:s.location.longitude,accuracy_m:s.location.accuracy_m}:{}),landmark,revision:s.revision});setS(prev=>({...prev,...data}));setReport(null)})
  }
  function locate(id){
    setGpsStatus(local.gpsWaiting)
    if(!navigator.geolocation){setGpsStatus(local.gpsDenied);return}
    navigator.geolocation.getCurrentPosition(p=>setPendingGps({id,coords:p.coords}),()=>setGpsStatus(local.gpsDenied),{enableHighAccuracy:true,timeout:8000,maximumAge:0})
  }
  useEffect(()=>{setPendingGps(null);setGpsStatus('');if(s?.session_id)locate(s.session_id)},[s?.session_id])
  useEffect(()=>{
    if(!s||!pendingGps||pendingGps.id!==s.session_id||busy||recording||recordingLock.current||sending.current)return
    setPendingGps(null);setGpsStatus('');savePosition(pendingGps.coords)
  },[pendingGps,busy,recording,s?.session_id,s?.revision])
  function gps(){if(s)locate(s.session_id)}
  async function voice(){
    if(recording){if(recorder.current?.state==='recording')recorder.current.stop();return}
    if(s)await startRecording(s,token)
  }
  async function startRecording(current,secret){
    if(recordingLock.current||sending.current)return
    recordingLock.current=true;setRecording(true);clearApprovedPlayback()
    try{
      if(!navigator.mediaDevices||!window.MediaRecorder)throw Error()
      stream.current=await navigator.mediaDevices.getUserMedia({audio:true})
      const media=new MediaRecorder(stream.current), parts=[]
      recorder.current=media
      media.ondataavailable=e=>{if(e.data.size)parts.push(e.data)}
      media.onstop=()=>{
        clearTimeout(timer.current);stream.current?.getTracks().forEach(track=>track.stop())
        const form=new FormData();form.append('audio',new Blob(parts,{type:media.mimeType||'audio/webm'}),'recording')
        perform(async()=>{
          const result=await request('/sessions/'+current.session_id+'/transcribe','POST',form,secret)
          const transcript=(result.text||'').trim()
          if(!transcript){setError(local.voiceEmpty);return}
          clearApprovedPlayback();append('user',transcript);setText('')
          const data=await request('/sessions/'+current.session_id+'/messages','POST',{kind:'text',value:transcript.slice(0,1000),revision:current.revision,input_source:'voice'},secret)
          received(data);setReport(null);speakReply(data,secret)
        }).finally(()=>{recordingLock.current=false;setRecording(false)})
      }
      media.start();timer.current=setTimeout(()=>{if(media.state==='recording')media.stop()},20000)
    }catch{stream.current?.getTracks().forEach(track=>track.stop());recordingLock.current=false;setRecording(false);setError(t.unavailable)}
  }
  async function close(){clearApprovedPlayback();await perform(async()=>{await request('/sessions/'+s.session_id,'DELETE');setS(null);setToken('');setReport(null);setText('');setLandmark('');setHistory([]);setHistoryWarning(false);setSessionArchived(false);setAccountOpen(null);setSelectedArchive(null);refreshArchives()})}
  async function newConversation(){setSidebarOpen(false);setAccountOpen(null);setSelectedArchive(null);if(s)await close();else{setText('');setHistory([]);setError('')}}
  return <div className="workspace" dir={lang==='fr'?'ltr':'rtl'} lang={lang==='fr'?'fr':'ar'}>
    {sidebarOpen&&<button className="sidebar-backdrop" onClick={()=>setSidebarOpen(false)} aria-label={nav.close}/>}
    <Sidebar lang={lang} account={account} items={archives} active={!!s} disabled={busy||recording||accountBusy} onNew={newConversation} onHistory={showHistory} onLogin={()=>openAccount('login')} onRegister={()=>openAccount('register')} onLogout={logout} saveHistory={saveHistory} onPreference={preference} open={sidebarOpen} onClose={()=>setSidebarOpen(false)} archiveId={selectedArchive}/>
    <div className="shell">
    <header><button className="mobile-menu" onClick={()=>setSidebarOpen(true)} aria-label={nav.open}>☰</button><div className="brand"><span className="brand-mark" aria-hidden="true">✚</span><div><strong>MedAI</strong><small>{t.sub}</small></div></div><label className="language">{t.language}<select value={lang} onChange={e=>setLang(e.target.value)} disabled={!!s||busy}><option value="fr">Français</option><option value="ar">العربية</option><option value="darija">الدارجة</option></select></label><div className="toolbar-status"><span className={'live-dot '+(health?.status==='ok'?'ready':'')}/><small>{health?.status==='ok'?(lang==='fr'?'Services locaux':lang==='ar'?'خدمات محلية':'خدمات محلية'):(lang==='fr'?'Prototype':lang==='ar'?'نموذج أولي':'نموذج جامعي')}</small></div></header>
    <main className={s?"session-main":""}>
      {!s&&<section className="intro"><div className="intro-copy"><h1>{t.title}</h1><p>{local.protocolNotice}</p></div><div className="hero-mark" aria-hidden="true">✚</div></section>}
      <section className="emergency" aria-label={t.call}><div className="emergency-heading"><span aria-hidden="true">!</span><div><h2>{t.call}</h2><p>{t.loud}</p></div></div><div className="numbers">{emergency.map(e=><a key={e.number} href={'tel:'+e.number}><strong>{e.number}</strong><small>{e[lang]}</small></a>)}</div>{s&&<button className="call-confirm" disabled={busy||recording||s.call_confirmed} onClick={()=>turn('call_confirm')}>{s.call_confirmed?'✓ '+t.callDone:t.confirmCall}</button>}</section>
      {accountOpen&&<Accounts key={accountOpen+String(selectedArchive)} initialMode={accountOpen} initialArchive={selectedArchive} lang={lang} account={account} onAccount={user=>{setAccount(user);setAccountOpen(null);setSelectedArchive(null)}} onLogout={logout} onHistoryChanged={refreshArchives} active={!!s||busy} onClose={()=>{setAccountOpen(null);setSelectedArchive(null)}}/>}
      {error&&<p className="error" role="alert">{error}</p>}
      {historyWarning&&<p className="history-warning" role="status">{a.failed}</p>}
      {!s?<section className="panel welcome"><div className="welcome-top"><div><h2>{t.conversation}</h2><p className="welcome-copy">{t.hint}</p></div>{account&&<div className="connected-account"><strong>{a.connected}</strong><small>{account.email}</small></div>}</div>
      {account&&<small className="archive-status"><span className="live-dot"/> {saveHistory?a.autoHistory:a.historyOff}</small>}
      <form className="composer landing-composer" onSubmit={e=>{e.preventDefault();if(text.trim())start(text)}}><textarea value={text} onChange={e=>setText(e.target.value)} placeholder={t.input} aria-label={t.input} maxLength={1000} disabled={busy} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();if(text.trim())start(text)}}}/><div><div className="composer-actions"><button type="button" className="secondary" disabled={busy} onClick={()=>start()}>{account?t.start:a.guest}</button><button type="button" className="voice-action" disabled={busy||!health?.asr_model_ready} onClick={()=>start('',true)}>🎙 {local.voiceStart}</button></div><button className="primary" disabled={busy||!text.trim()}>{busy?t.waiting:t.send} ↑</button></div></form>
</section>:<>
      <div className="session-layout">
      <section className="panel chat" aria-label={t.conversation}>
        <div className="chat-head"><div><h2>{t.conversation}</h2><small>{t.session} · {t.sub}</small></div><span className={'state '+s.mode}>{s.protocol?'Fiche '+s.protocol.version:'Prototype'}</span></div>
        <div className="chat-history" role="log" aria-live="polite" aria-label={t.conversation} ref={chatHistory}>
          {history.map((m,i)=><article key={m.id} className={'chat-turn '+m.role}>
            {m.role==='assistant'&&<span className="avatar" aria-hidden="true">✚</span>}
            <div className="turn-body"><div className="turn-name">{m.role==='user'?t.you:t.assistant}</div>
            {m.protocol&&(i!==history.length-1||!s.protocol||m.protocol.digest!==s.protocol.digest||m.protocol.step_id!==s.protocol.step_id)?<details className="bubble archived"><summary>{t.history}</summary><p>{m.content}</p></details>:<div className="bubble">{m.content}</div>}
            {m.role==='assistant'&&Number.isFinite(m.responseMs)&&i===history.length-1&&<small className="response-time" aria-label={lang==='fr'?'Temps de traitement':'مدة المعالجة'}>{(m.responseMs/1000).toLocaleString(lang==='fr'?'fr-FR':'ar-MA',{maximumFractionDigits:2})} s</small>}
            </div>
          </article>)}
          {busy&&<div className="thinking" role="status">{t.thinking}</div>}
        </div>
        <div className="chat-bottom">{health?.tts_ready&&!s.protocol&&<button className="listen-button" disabled={busy||recording} onClick={()=>speakReply()}>🔊 {local.listen}</button>}{audioNotice&&<small className="muted">{local.audioFailed}</small>}
        {!s.protocol&&!s.observation_question&&<details className="scenario-picker" ><summary>{s.scenario&&!s.scenario_confirmed?t.suggestion:t.situation}</summary>
        <div className="scenario-grid">{(s.scenario_options||ids.map((id,i)=>({id,label:t.situations[i]}))).map(o=><button className={s.scenario===o.id?'scenario selected':'scenario'} key={o.id} disabled={busy||recording} onClick={()=>turn('scenario',o.id)}>{o.label}</button>)}</div></details>}
        {s.guidance_available&&!s.guidance_confirmation&&<button className="primary start-guidance" disabled={busy||recording} onClick={()=>turn('scenario',s.scenario)}>{lang==='fr'?'Démarrer le guidage':lang==='ar'?'ابدأ الإرشاد':'بدا التوجيه'}</button>}
        {s.guidance_confirmation&&<div className="choices observation-choices">{[t.yes,t.no].map(value=><button key={value} className="secondary" disabled={busy||recording} onClick={()=>turn('text',value)}>{value}</button>)}</div>}
        {s.observation_question&&!s.guidance_confirmation&&<div className="choices observation-choices">{s.observation_options.map(c=><button key={c.id} disabled={busy||recording} className="secondary" onClick={()=>turn('text',c.label)}>{c.label}</button>)}</div>}
        {s.protocol&&<div className="step"><small>{s.protocol.fiche_id} · {s.protocol.version} · {s.protocol.step_id}{s.protocol.sources?.length>0&&<> · PDF p. {s.protocol.sources.map(r=>r.page).filter((p,i,a)=>a.indexOf(p)===i).join(', ')}</>}</small><div className="choices">{s.choices.map(c=><button key={c.id} disabled={busy||recording} className="primary" onClick={()=>turn('answer',c.id)}>{c.label}</button>)}<button className="secondary" disabled={busy||recording} onClick={()=>turn('repeat')}>{t.repeat}</button>{s.protocol.has_audio&&<button className="secondary" disabled={busy} onClick={playApproved}>🔊 Audio</button>}{s.protocol.metronome_bpm&&<button className="secondary" onClick={toggleMetronome}>{metronome?'■':'▶'} Métronome</button>}</div></div>}
        <form className="composer" onSubmit={e=>{e.preventDefault();if(text.trim())turn('text',text)}}><textarea aria-label={t.input} placeholder={t.input} maxLength={1000} value={text} onChange={e=>setText(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();if(text.trim()&&!busy&&!recording)turn('text',text)}}} disabled={busy||recording}/><div><button type="button" className="secondary" disabled={busy||(!recording&&!health?.asr_model_ready)} onClick={voice} title={!health?.asr_model_ready?t.voiceOff:t.microphone}>{recording?t.stop:'🎙 '+t.microphone}</button><button className="primary" disabled={busy||recording||!text.trim()}>{busy?t.waiting:t.send} ↑</button></div></form><small className="muted">{health?.asr_model_ready?t.voiceNote:t.voiceOff} · {account&&sessionArchived?(historyWarning?a.failed:a.saved):t.end}</small>
        </div>
      </section>
      <aside className="session-sidebar" aria-label={t.actions}>
      <section className="panel"><h2>{t.situationNote}</h2><div className="fields"><label>{t.victim}<select value={obs.victim} onChange={e=>setObs({...obs,victim:e.target.value})}>{[['inconnu',t.unknown],['adulte',t.adult],['enfant',t.child],['nourrisson',t.baby]].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>{[['consciousness',t.conscious],['breathing_normal',t.breathing]].map(([key,label])=><label key={key}>{label}<select value={obs[key]} onChange={e=>setObs({...obs,[key]:e.target.value})}><option value="inconnu">{t.unknown}</option><option value="oui">{t.yes}</option><option value="non">{t.no}</option></select></label>)}</div><label>{t.input}<input value={obs.circumstances} maxLength={250} onChange={e=>setObs({...obs,circumstances:e.target.value})}/></label><button className="secondary" disabled={busy||recording} onClick={saveObs}>{t.save}</button></section>
      <section className="panel"><div className="panel-top"><h2>{t.gps}</h2><button className="secondary" disabled={busy||recording} onClick={gps}>{t.gps}</button></div>{s.location&&<p className="position">{s.location.latitude!=null?Number(s.location.latitude).toFixed(5)+', '+Number(s.location.longitude).toFixed(5):''} {s.location.landmark}</p>}{gpsStatus&&<small className="muted" role="status">{gpsStatus}</small>}<form className="position-form" onSubmit={e=>{e.preventDefault();savePosition()}}><input aria-label={t.landmark} placeholder={t.landmark} value={landmark} maxLength={250} onChange={e=>setLandmark(e.target.value)}/><button className="secondary" disabled={busy||recording||!landmark.trim()}>{t.save}</button></form></section>
      <section className="panel"><div className="panel-top"><h2>{t.report}</h2><button className="secondary" disabled={busy||recording} onClick={()=>perform(async()=>setReport(await request('/sessions/'+s.session_id+'/bilan')))}>{t.report}</button></div>{report&&<><pre>{reportText(report)}</pre><button className="secondary" onClick={()=>navigator.clipboard.writeText(reportText(report)).catch(()=>setError(t.unavailable))}>{t.copy}</button></>}</section>
      <button className="finish" onClick={close} disabled={busy||recording}>{t.finish}</button>
      </aside></div></>}
    </main><footer>MedAI 3.1.0 · ENSA Tanger</footer>
  </div></div>
}
export default App
