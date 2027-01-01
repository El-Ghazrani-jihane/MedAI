import { useEffect, useRef, useState } from 'react'
import './App.css'
import LearningChat from './LearningChat.jsx'
import { matchLearningScenario } from './learningDialogue.js'
import { matchHealthInfo } from './healthInformation.js'
import Accounts, { ArchiveView, accountLabels, accountRequest, accountAuthHeaders } from './Accounts.jsx'
import Sidebar, { sidebarLabels } from './Sidebar.jsx'
import ReportHistory, { ReportIcon, reportHistoryLabels } from './ReportHistory.jsx'
import { reportFilename, downloadPdf } from './reportFiles.js'
import { localVoice, localUtterance } from './replyAudio.js'

const labels = {
  fr: { title:'Assistance d’urgence', sub:'Prototype académique · aucun diagnostic', call:'Appelez les secours maintenant', loud:'Activez le haut-parleur et suivez le régulateur.', start:'Ouvrir une session', language:'Langue', situation:'Quel type de situation observez-vous ?', input:'Décrivez ce que vous observez…', send:'Envoyer', victim:'Victime', adult:'Adulte', child:'Enfant', baby:'Nourrisson', unknown:'Inconnu', conscious:'Répond ?', breathing:'Respire normalement ?', yes:'Oui', no:'Non', situationNote:'Informations déclarées', save:'Enregistrer', gps:'Ma position GPS', landmark:'Repère ou adresse', report:'Bilan secouriste', finish:'Terminer la session', confirmCall:'Appel effectué', repeat:'Répéter', unavailable:'Service indisponible. Utilisez les numéros ci-dessus.', microphone:'Enregistrer la voix', stop:'Arrêter', voiceNote:'Parlez : la transcription est envoyée au dialogue. Confirmez les observations à la voix ou au clavier.', suggestion:'Scénario proposé — confirmez votre choix', blocked:'Aucun protocole approuvé pour cette situation. Contactez les secours.', callDone:'Appel déclaré', waiting:'Traitement…', situations:['Arrêt cardiaque','Étouffement','Hémorragie','Brûlure','Inconscience','AVC'] },
  ar: { title:'المساعدة في الطوارئ', sub:'نموذج أكاديمي · لا يقدم تشخيصًا', call:'اتصل بالطوارئ الآن', loud:'شغّل مكبر الصوت واتبع تعليمات المجيب.', start:'بدء جلسة', language:'اللغة', situation:'ما الحالة التي تلاحظها؟', input:'صف ما تلاحظه…', send:'إرسال', victim:'المصاب', adult:'بالغ', child:'طفل', baby:'رضيع', unknown:'غير معروف', conscious:'هل يستجيب؟', breathing:'هل يتنفس طبيعيًا؟', yes:'نعم', no:'لا', situationNote:'المعلومات المبلغ عنها', save:'حفظ', gps:'موقعي', landmark:'علامة أو عنوان', report:'ملخص الحالة', finish:'إنهاء الجلسة', confirmCall:'تم الاتصال', repeat:'إعادة', unavailable:'الخدمة غير متاحة. اتصل بالطوارئ.', microphone:'تسجيل الصوت', stop:'إيقاف', voiceNote:'يُرسل كلامك تلقائيًا. أكّد الملاحظات بالصوت أو الكتابة.', suggestion:'الحالة المقترحة — أكّد اختيارك', blocked:'لا توجد بطاقة معتمدة لهذه الحالة. اتصل بالطوارئ.', callDone:'تم الإبلاغ عن الاتصال', waiting:'جارٍ المعالجة…', situations:['توقف القلب','اختناق','نزيف','حروق','فقدان الوعي','سكتة دماغية'] },
  darija: { title:'المساعدة فحالة طارئة', sub:'نموذج جامعي · ماشي تشخيص', call:'عيط للطوارئ دابا', loud:'دير الهاتف فالسبيكر وتبع تعليمات اللي جاوبك.', start:'بدا الجلسة', language:'اللغة', situation:'شنو الحالة اللي كتشوف؟', input:'وصف لينا شنو كتشوف…', send:'صيفط', victim:'المصاب', adult:'كبير', child:'طفل', baby:'رضيع', unknown:'ما عارفش', conscious:'كيجاوب؟', breathing:'كيتنفس عادي؟', yes:'آه', no:'لا', situationNote:'المعلومات اللي قلتي', save:'سجل', gps:'الموقع ديالي', landmark:'علامة ولا عنوان', report:'ملخص الحالة', finish:'سالي الجلسة', confirmCall:'عيطت', repeat:'عاود', unavailable:'الخدمة ما خداماش. عيط للطوارئ.', microphone:'سجل الصوت', stop:'حبس', voiceNote:'الهضرة كتمشي للمحادثة. أكد المعلومات بالصوت ولا بالكتابة.', suggestion:'الحالة المقترحة — أكد الاختيار ديالك', blocked:'ما كايناش بطاقة مصادق عليها. عيط للطوارئ.', callDone:'العيطة تسجلات', waiting:'تسنى…', situations:['القلب وقف','شرق','الدم بزاف','تحرق','ما واعيش','جلطة'] },
}
const conversationLabels = {
  fr:{conversation:'Conversation',you:'Vous',assistant:'MedAI',hint:'Pour vous-même ou pour quelqu’un d’autre, décrivez la situation. Les consignes proviennent uniquement de fiches approuvées.',voiceOff:'Reconnaissance vocale indisponible',history:'Ancienne étape — ne pas utiliser comme consigne actuelle',session:'Session active',actions:'Informations de la session',observationSaved:'Informations déclarées enregistrées',thinking:'MedAI analyse votre message…',end:'Le dialogue est effacé à la fin de la session.'},
  ar:{conversation:'المحادثة',you:'أنت',assistant:'MedAI',hint:'صف ما يحدث لك أو لشخص آخر. التعليمات من بطاقات معتمدة فقط.',voiceOff:'التعرف على الصوت غير متاح',history:'خطوة سابقة — لا تستخدمها كتعليمات حالية',session:'جلسة نشطة',actions:'معلومات الجلسة',observationSaved:'تم حفظ المعلومات',thinking:'جارٍ تحليل الرسالة…',end:'تُمسح المحادثة عند انتهاء الجلسة.'},
  darija:{conversation:'المحادثة',you:'نتا',assistant:'MedAI',hint:'وصف شنو واقع ليك ولا لشي واحد آخر. التعليمات غير من البطاقات المصادق عليها.',voiceOff:'الصوت ما متاحش',history:'مرحلة قديمة — ما تستعملهاش كتعليمات دابا',session:'جلسة خدامة',actions:'معلومات الجلسة',observationSaved:'تسجلات المعلومات',thinking:'كنحللو الرسالة…',end:'المحادثة كتتمسح منين كتسالي الجلسة.'},
}
const careCopy={
  fr:{subject:'Personne concernée', self:'Moi-même', other:'Une autre personne', unknown:'Non renseigné', who:'Qui est concerné ?', own:'Vous', someone:'La personne concernée', age:'Groupe d’âge', selfBreathing:'Respirez-vous normalement ?', notAssessed:'Non évaluée', desc:'Décrivez ce qui vous arrive ou ce qui arrive à quelqu’un…', situation:'Situation déclarée (pas un diagnostic)', report:'Bilan de transmission', reportInfo:'À lire au régulateur ou à remettre à l’équipe de secours. Ne retardez pas l’appel pour préparer le bilan.', reportPrivacy:'Le PDF peut contenir votre localisation et des données sensibles. Partagez-le uniquement avec les secours.', download:'Télécharger le PDF', reportError:'Le bilan n’a pas pu être récupéré. Réessayez sans retarder l’appel.', reportBusy:'Préparation…', callNo:'Non déclaré', callYes:'Déclaré', circumstances:'Circonstances', steps:'Étapes confirmées dans le dialogue (pas une preuve de réalisation)', editSubject:'Préciser la personne', confirmChange:'Changer la personne concernée réinitialise ses observations. Continuer ?', time:'Édité le', startTime:'Début de session', readReport:'Afficher le bilan', finishHint:'Téléchargez le bilan avant de terminer si vous souhaitez le conserver.'},
  ar:{subject:'الشخص المعني', self:'أنا المصاب', other:'شخص آخر', unknown:'غير مذكور', who:'من المعني بالحالة؟', own:'أنت', someone:'الشخص المعني', age:'الفئة العمرية', selfBreathing:'هل تتنفس بشكل طبيعي؟', notAssessed:'غير مقيّمة', desc:'صف ما يحدث لك أو لشخص آخر…', situation:'الحالة المبلغ عنها (ليست تشخيصا)', report:'ملخص تسليم الحالة', reportInfo:'اقرأ الملخص للمجيب أو سلمه لفريق الإسعاف. لا تؤخر الاتصال بالطوارئ.', reportPrivacy:'قد يحتوي الملف على موقعك ومعلومات حساسة. شاركه مع الإسعاف فقط.', download:'تحميل PDF', reportError:'تعذر تحميل الملخص. حاول مجددًا دون تأخير الاتصال.', reportBusy:'جارٍ التحضير…', callNo:'لم يبلغ عنه', callYes:'تم الإبلاغ', circumstances:'الظروف', steps:'الخطوات المؤكدة في الحوار (ليست دليلا على التنفيذ)', editSubject:'حدد الشخص', confirmChange:'سيتم إعادة ضبط الملاحظات عند تغيير الشخص. متابعة؟', time:'تاريخ التقرير', startTime:'بداية الجلسة', readReport:'عرض الملخص', finishHint:'حمّل الملخص قبل إنهاء الجلسة إذا أردت الاحتفاظ به.'},
  darija:{subject:'شكون المعني', self:'أنا', other:'شي واحد آخر', unknown:'ما معروفش', who:'شكون اللي فيه الحالة؟', own:'نتا', someone:'المصاب', age:'العمر', selfBreathing:'واش كتنفس عادي؟', notAssessed:'ما تقيماتش', desc:'وصف شنو واقع ليك ولا لشي واحد آخر…', situation:'الحالة اللي قلتي (ماشي تشخيص)', report:'ملخص للإسعاف', reportInfo:'قرا الملخص للي جاوبك أو عطيه للإسعاف. ما تأخرش العيطة باش توجد الملخص.', reportPrivacy:'الملف يقدر يكون فيه الموقع ومعلومات حساسة. عطيه غير للإسعاف.', download:'حمّل PDF', reportError:'ما قدرناش نجيبو الملخص. عاود بلا ما تأخر العيطة.', reportBusy:'كنوجدو…', callNo:'ما تسجلاتش', callYes:'تسجلات', circumstances:'شنو وقع', steps:'المراحل المؤكدة فالهضرة (ماشي دليل على التنفيذ)', editSubject:'حدد شكون', confirmChange:'تبديل الشخص غادي يحيد الملاحظات القديمة. نكملو؟', time:'وقت التقرير', startTime:'بداية الجلسة', readReport:'شوف الملخص', finishHint:'حمّل الملخص قبل ما تسالي إلا بغيتي تحتافظ به.'}
}
const ids=['arret_cardiaque','etouffement','hemorragie','brulure','inconscience','avc']
const emergency = [{number:'141',fr:'SAMU',ar:'الإسعاف الطبي',darija:'SAMU'}, {number:'15',fr:'Protection civile',ar:'الوقاية المدنية',darija:'الوقاية المدنية'}, {number:'112',fr:'Urgence mobile',ar:'طوارئ الهاتف المحمول',darija:'طوارئ الهاتف'}]

function App({initialLearning=false}){
  const [learning,setLearning]=useState(()=>initialLearning?{prompt:""}:null)
  const [lang,setLang]=useState('fr')
  const [voiceEnabled,setVoiceEnabled]=useState(()=>{try{return localStorage.getItem('medai.voice.enabled')==='1'}catch{return false}})
  const voiceEnabledRef=useRef(voiceEnabled)
  const voiceCopy={
    fr:{label:'Réponses',text:'Texte',voice:'Voix',guest:'Mode invité',home:'Premiers secours',welcome:'Comment puis-je vous aider ?',audioUnavailable:'Audio indisponible. Lisez la réponse à l’écran.',signedOnly:'Pour cette étape, seul un audio approuvé est autorisé.',record:'Microphone',source:'Réponse vocale locale',locate:'Localiser',showReport:'Afficher'},
    ar:{label:'الإجابات',text:'نص',voice:'صوت',guest:'وضع الضيف',home:'الإسعافات الأولية',welcome:'كيف يمكنني مساعدتك؟',audioUnavailable:'الصوت غير متاح. اقرأ الإجابة.',signedOnly:'يُسمح فقط بصوت معتمد لهذه الخطوة.',record:'ميكروفون',source:'إجابة صوتية محلية',locate:'حدد الموقع',showReport:'عرض'},
    darija:{label:'الأجوبة',text:'كتابة',voice:'صوت',guest:'بلا حساب',home:'الإسعافات الأولية',welcome:'كيفاش نقدر نعاونك؟',audioUnavailable:'الصوت ما متاحش. قرا الجواب.',signedOnly:'غير الصوت المصادق عليه لهد المرحلة.',record:'ميكروفون',source:'جواب صوتي محلي',locate:'حدد الموقع',showReport:'عرض'}
  }[lang]
  const [account,setAccount]=useState(null)
  const [accountOpen,setAccountOpen]=useState(null)
  const [saveHistory,setSaveHistory]=useState(()=>{try{return localStorage.getItem('medai.archive.disabled')!=='1'}catch{return true}})
  const [archives,setArchives]=useState([]), [selectedArchive,setSelectedArchive]=useState(null), [sidebarOpen,setSidebarOpen]=useState(false), [accountBusy,setAccountBusy]=useState(false)
  const [archiveRefresh,setArchiveRefresh]=useState(0)
  const [reportsOpen,setReportsOpen]=useState(false), [guestReports,setGuestReports]=useState([]), [reportHistoryRefresh,setReportHistoryRefresh]=useState(0)
  const rh=reportHistoryLabels(lang)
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
  const [reportBusy,setReportBusy]=useState(false), [reportError,setReportError]=useState('')
  const reportRequest=useRef(null)
  const [obs,setObs]=useState({victim:'inconnu',consciousness:'inconnu',breathing_normal:'inconnu',circumstances:''})
  const [landmark,setLandmark]=useState('')
  const [recording,setRecording]=useState(false)
  const [pendingGps,setPendingGps]=useState(null), [gpsStatus,setGpsStatus]=useState(''), [audioNotice,setAudioNotice]=useState(false)
  const audioRequest=useRef(null), recordingLock=useRef(false)
  const local={fr:{listen:'Écouter la réponse',voiceEmpty:'Aucune parole détectée. Réessayez.',gpsWaiting:'Recherche de la position…',gpsDenied:'Position non disponible. Indiquez un repère.',audioFailed:'Appuyez sur Écouter pour entendre la réponse.',voiceStart:'Parler à MedAI',protocolNotice:'Prototype de secours — suivre le régulateur.'},ar:{listen:'استمع للإجابة',voiceEmpty:'لم يتم التعرف على كلام. حاول مجددًا.',gpsWaiting:'جارٍ تحديد الموقع…',gpsDenied:'الموقع غير متاح. اذكر علامة قريبة.',audioFailed:'اضغط للاستماع.',voiceStart:'تحدث إلى MedAI',protocolNotice:'نموذج أولي — اتبع المجيب.'},darija:{listen:'سمع الجواب',voiceEmpty:'ما تسمع حتى كلام. عاود جرب.',gpsWaiting:'كنقلبو على الموقع…',gpsDenied:'الموقع ما متاحش. قول علامة قريبة.',audioFailed:'ضغط باش تسمع الجواب.',voiceStart:'هضر مع MedAI',protocolNotice:'نموذج جامعي — تبع تعليمات المجيب.'}}[lang]
  const recorder=useRef(null), timer=useRef(null), stream=useRef(null)
  const c=careCopy[lang]
  const t={...labels[lang],...conversationLabels[lang],input:c.desc,report:c.report}
  const nav=sidebarLabels(lang)
  function exitLearning(){
    setLearning(null)
    if(window.location.pathname.replace(/\/$/,"")==="/formation")window.history.replaceState(window.history.state,"","/")
  }
  function openLearning(prompt=""){
    if(s||busy||recording||reportBusy||accountBusy)return
    clearApprovedPlayback();setReportsOpen(false);setSelectedArchive(null);setAccountOpen(null);setSidebarOpen(false);setText("");setError("")
    setLearning({prompt})
    if(window.location.pathname!=="/formation")window.history.replaceState(window.history.state,"","/formation")
  }
  function submitLanding(){
    if(!text.trim())return
    if(matchLearningScenario(text)||matchHealthInfo(text)){openLearning(text);return}
    start(text)
  }
  function refreshArchives(){setArchiveRefresh(value=>value+1)}
  useEffect(()=>{let live=true;if(!account){setArchives([]);return}accountRequest('/history').then(items=>{if(live)setArchives(items)}).catch(()=>{});return()=>{live=false}},[account?.email,s?.revision,archiveRefresh])
  function preference(value){setSaveHistory(value);try{localStorage.setItem('medai.archive.disabled',value?'0':'1')}catch{}}
  function showHistory(id){if(s||busy||recording||!account)return;exitLearning();setReportsOpen(false);setSelectedArchive(id);setSidebarOpen(false);setAccountOpen(null)}
  function openAccount(mode){if(s||busy||recording||reportBusy)return;exitLearning();setReportsOpen(false);clearApprovedPlayback();setSelectedArchive(null);setAccountOpen(mode);setSidebarOpen(false)}
  async function logout(){if(accountBusy||busy||recording||reportBusy)return;setAccountBusy(true);setError('');try{await accountRequest('/accounts/logout','POST');clearApprovedPlayback();exitLearning();setAccount(null);setReportsOpen(false);setGuestReports([]);setAccountOpen(null);setSelectedArchive(null);setArchives([]);setSessionArchived(false);setHistoryWarning(false);setSidebarOpen(false)}catch{setError(a.unavailable)}finally{setAccountBusy(false)}}
  useEffect(()=>{const el=chatHistory.current;if(el)el.scrollTop=el.scrollHeight},[history,busy,reportsOpen])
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
  useEffect(()=>()=>{audioRequest.current?.abort();window.speechSynthesis?.cancel();if(audioUrl.current)URL.revokeObjectURL(audioUrl.current);approvedPlayer.current?.pause();audioContext.current?.close().catch(()=>{})},[])
  function clearApprovedPlayback(){
    audioRequest.current?.abort();window.speechSynthesis?.cancel();setAudioNotice(false);setMetronome(false)
    approvedPlayer.current?.pause();if(audioUrl.current){URL.revokeObjectURL(audioUrl.current);audioUrl.current=null}
  }
  function changeVoice(enabled){
    voiceEnabledRef.current=enabled;setVoiceEnabled(enabled)
    try{localStorage.setItem('medai.voice.enabled',enabled?'1':'0')}catch{}
    clearApprovedPlayback()
  }
  async function speakReply(data=s,secret=token){
    if(!data||!secret||!voiceEnabledRef.current)return
    clearApprovedPlayback()
    const control=new AbortController();audioRequest.current=control
    const active=()=>!control.signal.aborted&&voiceEnabledRef.current
    // Une fiche clinique n'est jamais lue par une synthèse vocale : audio signé uniquement.
    const clinical=data.mode==='guidance'||!!data.protocol
    if(clinical&&!data.protocol?.has_audio){setAudioNotice(true);return}
    async function serverAudio(){
      if(!active())return
      try{
        const route=clinical?'audio':'reply-audio'
        const response=await fetch('/v1/sessions/'+data.session_id+'/'+route+'?revision='+data.revision,{headers:{Authorization:'Bearer '+secret},cache:'no-store',signal:control.signal})
        if(!response.ok)throw Error()
        const blob=await response.blob();if(!active())return
        audioUrl.current=URL.createObjectURL(blob);approvedPlayer.current=new Audio(audioUrl.current)
        await approvedPlayer.current.play()
      }catch{if(active())setAudioNotice(true)}
    }
    if(!clinical&&window.speechSynthesis&&typeof SpeechSynthesisUtterance==='function'){
      try{
        const voice=localVoice(window.speechSynthesis.getVoices(),data.language)
        const utterance=localUtterance(data.message,data.language,voice)
        if(utterance&&active()){
          utterance.onerror=()=>{if(active())serverAudio()}
          window.speechSynthesis.speak(utterance)
          return
        }
      }catch{/* Repli vers la synthèse exécutée dans le conteneur local. */}
    }
    await serverAudio()
  }
  async function toggleMetronome(){if(!voiceEnabledRef.current)return;if(metronome){setMetronome(false);return}try{audioContext.current??=new AudioContext();await audioContext.current.resume();setMetronome(true)}catch{setError(t.unavailable)}}
  function reportText(r){
    const value=v=>({oui:t.yes,non:t.no,inconnu:c.unknown,adulte:t.adult,enfant:t.child,nourrisson:t.baby}[v]||c.unknown)
    return [
      c.report,c.reportInfo,'—',
      c.subject+': '+(c[r.subject]||c.unknown),
      c.situation+': '+(r.scenario_reported?t.situations[ids.indexOf(r.scenario_reported)]:c.unknown),
      c.age+': '+value(r.victim),
      t.conscious+': '+(r.subject==='other'?value(r.consciousness_reported):c.notAssessed),
      t.breathing+': '+value(r.breathing_normal_reported),
      t.confirmCall+': '+(r.call_confirmed?c.callYes:c.callNo),
      t.landmark+': '+(r.location_reported?.landmark||c.unknown),
      ({fr:'GPS de l’appareil (à vérifier)',ar:'موقع الجهاز (تحقق منه)',darija:'موقع الجهاز (تأكد منو)'}[lang])+': '+(r.location_reported?.latitude!=null?r.location_reported.latitude+', '+r.location_reported.longitude:c.unknown),
      ...(r.case_observations||[]).map(item=>item.question+' '+value(item.answer)),
      c.circumstances+': '+(r.circumstances_reported||c.unknown),
      c.steps+': '+(r.confirmed_steps?.length||0),
      c.startTime+' (UTC): '+r.started_at,
    ].join('\n')
  }
  useEffect(()=>{
    // Aucune lecture de bilan ancien après changement de session/révision.
    setReport(null);setReportError('');reportRequest.current?.abort()
  },[s?.session_id,s?.revision])
  useEffect(()=>()=>reportRequest.current?.abort(),[])
  async function fetchReport(pdf=false){
    if(!s||reportBusy)return
    setReportBusy(true);setReportError('')
    const control=new AbortController();reportRequest.current=control
    try{
      const path='/v1/sessions/'+s.session_id+'/bilan'+(pdf?'/pdf?revision='+s.revision:'')
      const direct=()=>fetch(path,{headers:{Authorization:'Bearer '+token},cache:'no-store',signal:control.signal})
      let result, archived=false
      if(pdf&&account){
        // L'API génère une seule copie et l'enregistre sous le compte authentifié.
        // Le mode secours reste disponible si l'archivage du compte échoue.
        try{
          result=await fetch('/v1/reports/export',{method:'POST',headers:{...accountAuthHeaders(),'Content-Type':'application/json','X-MedAI-Action':'1'},credentials:'same-origin',body:JSON.stringify({session_id:s.session_id,session_token:token,revision:s.revision}),cache:'no-store',signal:control.signal})
          archived=result.ok&&result.headers.get('X-MedAI-Archive')==='saved'
        }catch{if(control.signal.aborted)return}
        if(!result?.ok)result=await direct()
      }else result=await direct()
      if(!result.ok)throw Error()
      if(pdf){
        if(!result.headers.get('content-type')?.includes('application/pdf'))throw Error()
        const blob=await result.blob()
        if(control.signal.aborted)return
        const filename=reportFilename(result)
        downloadPdf(blob,filename)
        if(account){
          if(archived)setReportHistoryRefresh(v=>v+1)
          else setReportError(rh.logFailed)
        }else{
          const id=crypto.randomUUID?.()||Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('')
          setGuestReports(old=>[{id,filename,downloaded_at:new Date().toISOString(),available:true,blob},...old])
        }
      }else{
        const data=await result.json()
        if(!control.signal.aborted)setReport(data)
      }
    }catch{if(!control.signal.aborted)setReportError(c.reportError)}
    finally{if(reportRequest.current===control)setReportBusy(false)}
  }
  function chooseSubject(value){
    if(!s||busy||recording)return
    if(s.subject!=='unknown'&&s.subject!==value&&!window.confirm(c.confirmChange))return
    turn('subject',value)
  }

  useEffect(()=>()=>{clearTimeout(timer.current);stream.current?.getTracks().forEach(track=>track.stop())},[])
  useEffect(()=>{
    const offline=()=>{clearApprovedPlayback();setS(prev=>prev?{...prev,protocol:null,choices:[],mode:'blocked',message:labels[prev.language].unavailable}:null);setError(t.unavailable)}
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
    if(learning||sending.current)return
    let created=null
    await perform(async()=>{
      setHistoryWarning(false);setReportsOpen(false)
      const data=await request('/sessions','POST',{language:lang,save_history:!!account&&saveHistory},'')
      created=data;setSelectedArchive(null);setSessionArchived(data.history_saved===true);if(account&&saveHistory&&!data.history_saved)setHistoryWarning(true);setToken(data.token);setHistory([]);received(data);setReport(null);setAccountOpen(null)
      if(initial.trim()){
        append('user',initial);setText('')
        try{const reply=await request('/sessions/'+data.session_id+'/messages','POST',{kind:'text',value:initial,revision:data.revision},data.token);received(reply);speakReply(reply,data.token)}
        catch(e){append('assistant',t.unavailable);throw e}
      }else if(!recordVoice){speakReply(data,data.token)}
    })
    if(recordVoice&&created)await startRecording(created,created.token)
  }
  async function turn(kind,value=''){
    if(!s||sending.current||recordingLock.current)return
    clearApprovedPlayback()
    const spoken=kind==='subject'?c[value]:kind==='scenario'?t.situations[ids.indexOf(value)]:kind==='answer'?s.choices.find(c=>c.id===value)?.label:kind==='call_confirm'?t.confirmCall:kind==='repeat'?t.repeat:value
    await perform(async()=>{
      append('user',spoken||value)
      if(kind==='text')setText('')
      try{
        const data=await request('/sessions/'+s.session_id+'/messages','POST',{kind,value,revision:s.revision})
        received(data);setReport(null);speakReply(data,token)
      }catch(e){append('assistant',t.unavailable);throw e}
    })
  }
  async function saveObs(){
    clearApprovedPlayback()
    await perform(async()=>{const data=await request('/sessions/'+s.session_id+'/observations','POST',{...obs,revision:s.revision});append('user',t.observationSaved);received(data);setReport(null);speakReply(data,token)})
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
  async function newConversation(){exitLearning();setReportsOpen(false);setSidebarOpen(false);setAccountOpen(null);setSelectedArchive(null);if(s)await close();else{setText('');setHistory([]);setError('')}}
  if(accountOpen&&!account&&!s)return <Accounts key={accountOpen} initialMode={accountOpen} lang={lang} onAccount={user=>{setReportsOpen(false);setGuestReports([]);setArchives([]);setAccount(user);setAccountOpen(null);setSelectedArchive(null);setError('')}} onClose={()=>setAccountOpen(null)}/>
  return <div className={'workspace '+(!account?'guest-workspace':'')} dir={lang==='fr'?'ltr':'rtl'} lang={lang==='fr'?'fr':'ar'}>
    {account&&sidebarOpen&&<button className="sidebar-backdrop" onClick={()=>setSidebarOpen(false)} aria-label={nav.close}/>}
    {account&&<Sidebar lang={lang} account={account} items={archives} active={!!s} disabled={busy||recording||accountBusy||reportBusy} onNew={newConversation} onHistory={showHistory} onLogout={logout} saveHistory={saveHistory} onPreference={preference} open={sidebarOpen} onClose={()=>setSidebarOpen(false)} archiveId={selectedArchive}/>}
    <div className="shell">
    <header className="app-header">
      {account&&<button className="mobile-menu" onClick={()=>setSidebarOpen(true)} aria-label={nav.open}>☰</button>}
      <div className="brand">{!account&&<img className="brand-mark medai-logo" src="/medai-192.png" alt="" aria-hidden="true"/>}<div><strong>{account?voiceCopy.home:'MedAI'}</strong><small>{t.sub}</small></div></div>
      <div className="header-actions">
        <label className="language"><span>{t.language}</span><select value={lang} onChange={e=>{clearApprovedPlayback();setLang(e.target.value)}} disabled={!!s||busy||!!learning}><option value="fr">Français</option><option value="ar">العربية</option><option value="darija">الدارجة</option></select></label>
        {!learning&&<div className="voice-preference" role="group" aria-label={voiceCopy.label}><span className="voice-label">{voiceCopy.label}</span><div className="voice-segments"><button aria-pressed={!voiceEnabled} onClick={()=>changeVoice(false)}>{voiceCopy.text}</button><button aria-pressed={voiceEnabled} onClick={()=>changeVoice(true)} title={voiceCopy.source}>◖)) {voiceCopy.voice}</button></div></div>}
        <button className={'reports-nav '+(reportsOpen?'reports-nav-active':'')} aria-label={rh.title} title={rh.title} aria-pressed={reportsOpen} disabled={busy||recording||accountBusy} onClick={()=>{exitLearning();if(reportsOpen){setReportsOpen(false);return}clearApprovedPlayback();setSelectedArchive(null);setReportsOpen(true);setSidebarOpen(false)}}><ReportIcon/></button>
        {!account&&!s&&<div className="guest-actions"><button className="secondary" disabled={busy} onClick={()=>openAccount('login')}>{a.login}</button><button className="primary" disabled={busy} onClick={()=>openAccount('register')}>{a.register}</button></div>}
      </div>
    </header>
    <main className={s?"session-main":""}>
      
      <section className="emergency" aria-label={learning?"En cas d’urgence réelle":t.call}><div className="emergency-heading"><span aria-hidden="true">!</span><div><h2>{learning?"En cas d’urgence réelle":t.call}</h2><p>{learning?"Appelez les secours et suivez le régulateur. Aucun appel à effectuer pour un exercice fictif.":t.loud}</p></div></div><div className="numbers">{emergency.map(e=><a key={e.number} href={'tel:'+e.number}><strong>{e.number}</strong><small>{e[lang]}</small></a>)}</div>{s&&<button className="call-confirm" disabled={busy||recording||s.call_confirmed} onClick={()=>{setReportsOpen(false);turn('call_confirm')}}>{s.call_confirmed?'✓ '+t.callDone:t.confirmCall}</button>}</section>
      {error&&<p className="error" role="alert">{error}</p>}
      {historyWarning&&<p className="history-warning" role="status">{a.failed}</p>}
      {learning&&!s?<LearningChat initialPrompt={learning.prompt} onExit={exitLearning}/>:reportsOpen?<ReportHistory key={account?.email||'guest'} lang={lang} account={account} guestItems={guestReports} onRemoveGuest={id=>setGuestReports(old=>old.filter(item=>item.id!==id))} refresh={reportHistoryRefresh} onBack={()=>setReportsOpen(false)}/>:account&&selectedArchive&&!s?<ArchiveView key={selectedArchive} lang={lang} id={selectedArchive} onClose={()=>setSelectedArchive(null)} onHistoryChanged={refreshArchives}/>:!s?<section className="welcome"><div className="welcome-top"><img className="welcome-mark medai-logo" src="/medai-192.png" alt="" aria-hidden="true"/><h1>{voiceCopy.welcome}</h1><p className="welcome-copy">{t.hint}</p></div>
      <form className="composer landing-composer" onSubmit={e=>{e.preventDefault();submitLanding()}}><textarea value={text} onChange={e=>setText(e.target.value)} placeholder={t.input} aria-label={t.input} maxLength={1000} disabled={busy} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();submitLanding()}}}/><div><div className="composer-actions"><button type="button" className="secondary" disabled={busy} onClick={()=>start()}>{account?t.start:a.guest}</button><button type="button" className="voice-action" disabled={busy||!health?.asr_model_ready} onClick={()=>start('',true)}>🎙 {local.voiceStart}</button></div><button className="primary" disabled={busy||!text.trim()}>{busy?t.waiting:t.send} ↑</button></div></form>
      <button type="button" className="training-entry" disabled={busy||recording||accountBusy||reportBusy} onClick={()=>openLearning()}>{lang==='fr'?'Information santé, médicaments et premiers secours (FR)':lang==='ar'?'تدريب تعليمي — محاكاة بالفرنسية':'تدريب تعليمي — محاكاة بالفرنسية'}</button>
</section>:<>
      <div className="session-layout">
      <section className="panel chat" aria-label={t.conversation}>
        <div className="chat-head"><div><h2>{t.conversation}</h2><small>{t.session} · {t.sub}</small></div><span className={'state '+s.mode}>{s.protocol?'Fiche '+s.protocol.version:'Prototype'}</span></div>
        <div className="chat-history" role="log" aria-live="polite" aria-label={t.conversation} ref={chatHistory}>
          {history.map((m,i)=><article key={m.id} className={'chat-turn '+m.role}>
            {m.role==='assistant'&&<img className="avatar medai-logo" src="/medai-192.png" alt="" aria-hidden="true"/>}
            <div className="turn-body"><div className="turn-name">{m.role==='user'?t.you:t.assistant}</div>
            {m.protocol&&(i!==history.length-1||!s.protocol||m.protocol.digest!==s.protocol.digest||m.protocol.step_id!==s.protocol.step_id)?<details className="bubble archived"><summary>{t.history}</summary><p>{m.content}</p></details>:<div className="bubble">{m.content}</div>}
            {m.role==='assistant'&&Number.isFinite(m.responseMs)&&i===history.length-1&&<small className="response-time" aria-label={lang==='fr'?'Temps de traitement':'مدة المعالجة'}>{(m.responseMs/1000).toLocaleString(lang==='fr'?'fr-FR':'ar-MA',{maximumFractionDigits:2})} s</small>}
            </div>
          </article>)}
          {busy&&<div className="thinking" role="status">{t.thinking}</div>}
        </div>
        <div className="chat-bottom">{voiceEnabled&&(!s.protocol||s.protocol.has_audio)&&<button className="listen-button" disabled={busy||recording} onClick={()=>speakReply()}>◖)) {local.listen}</button>}{voiceEnabled&&audioNotice&&<small className="muted" role="status">{s.protocol&&!s.protocol.has_audio?voiceCopy.signedOnly:voiceCopy.audioUnavailable}</small>}
        {!s.protocol&&s.mode==='clarify'&&s.scenario&&!s.scenario_confirmed&&!s.subject_question&&<div className="choices scenario-confirmation"><button className="primary" disabled={busy||recording} onClick={()=>turn('text',t.yes)}>{lang==='fr'?'Oui, c’est bien la situation':t.yes}</button><button className="secondary" disabled={busy||recording} onClick={()=>turn('text',t.no)}>{t.no}</button></div>}
        {s.case_reference&&!s.protocol&&<div className="case-reference"><span>{lang==='fr'?'Documentation publique — à consulter sans retarder les secours':lang==='ar'?'مرجع عام — دون تأخير الاتصال بالطوارئ':'مرجع عام — بلا ما تأخر العيطة للإسعاف'}</span><a href={s.case_reference.url} target="_blank" rel="noopener noreferrer">{s.case_reference.name} ↗</a></div>}
        {!s.protocol&&!s.observation_question&&!s.subject_question&&!s.subject_confirmation&&<details className="scenario-picker" ><summary>{s.scenario&&!s.scenario_confirmed?t.suggestion:t.situation}</summary>
        <div className="scenario-grid">{(s.scenario_options||ids.map((id,i)=>({id,label:t.situations[i]}))).map(o=><button className={s.scenario===o.id?'scenario selected':'scenario'} key={o.id} disabled={busy||recording} onClick={()=>turn('scenario',o.id)}>{o.label}</button>)}</div></details>}
        {s.guidance_available&&!s.guidance_confirmation&&<button className="primary start-guidance" disabled={busy||recording} onClick={()=>turn('scenario',s.scenario)}>{lang==='fr'?'Démarrer le guidage':lang==='ar'?'ابدأ الإرشاد':'بدا التوجيه'}</button>}
        {s.subject_question&&!s.subject_confirmation&&<div className="choices subject-choices">{s.subject_options.map(o=><button key={o.id} className="secondary" disabled={busy||recording} onClick={()=>chooseSubject(o.id)}>{o.label}</button>)}</div>}
        {s.subject_confirmation&&<div className="choices">{[t.yes,t.no].map(value=><button key={value} className="secondary" disabled={busy||recording} onClick={()=>turn('text',value)}>{value}</button>)}</div>}
        {s.guidance_confirmation&&<div className="choices observation-choices">{[t.yes,t.no].map(value=><button key={value} className="secondary" disabled={busy||recording} onClick={()=>turn('text',value)}>{value}</button>)}</div>}
        {s.observation_question&&!s.guidance_confirmation&&<div className="choices observation-choices">{s.observation_options.map(c=><button key={c.id} disabled={busy||recording} className="secondary" onClick={()=>turn('text',c.label)}>{c.label}</button>)}</div>}
        {s.protocol&&<div className="step"><small>{s.protocol.fiche_id} · {s.protocol.version} · {s.protocol.step_id}{s.protocol.sources?.length>0&&<> · PDF p. {s.protocol.sources.map(r=>r.page).filter((p,i,a)=>a.indexOf(p)===i).join(', ')}</>}</small><div className="choices">{s.choices.map(c=><button key={c.id} disabled={busy||recording} className="primary" onClick={()=>turn('answer',c.id)}>{c.label}</button>)}<button className="secondary" disabled={busy||recording} onClick={()=>turn('repeat')}>{t.repeat}</button>{voiceEnabled&&s.protocol.metronome_bpm&&<button className="secondary" onClick={toggleMetronome}>{metronome?'■':'▶'} Métronome</button>}</div></div>}
        <form className="composer" onSubmit={e=>{e.preventDefault();if(text.trim())turn('text',text)}}><textarea aria-label={t.input} placeholder={t.input} maxLength={1000} value={text} onChange={e=>setText(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();if(text.trim()&&!busy&&!recording)turn('text',text)}}} disabled={busy||recording}/><div><button type="button" className="secondary" disabled={busy||(!recording&&!health?.asr_model_ready)} onClick={voice} title={!health?.asr_model_ready?t.voiceOff:t.microphone}>{recording?t.stop:'🎙 '+t.microphone}</button><button className="primary" disabled={busy||recording||!text.trim()}>{busy?t.waiting:t.send} ↑</button></div></form><small className="muted">{health?.asr_model_ready?t.voiceNote:t.voiceOff} · {account&&sessionArchived?(historyWarning?a.failed:a.saved):t.end}</small>
        </div>
      </section>
      <aside className="session-sidebar" aria-label={t.actions}>
      <section className="panel"><h2>{t.situationNote}</h2><div className="subject-card"><span>{c.subject}</span><strong>{c[s.subject]||c.unknown}</strong>{!s.subject_confirmation&&<details><summary>{c.editSubject}</summary><div className="subject-controls">{["self","other","unknown"].map(role=><button type="button" key={role} className="secondary" disabled={busy||recording||s.subject===role} onClick={()=>chooseSubject(role)}>{c[role]}</button>)}</div></details>}</div><div className="fields"><label>{c.age}<select value={obs.victim} onChange={e=>setObs({...obs,victim:e.target.value})}>{[['inconnu',t.unknown],['adulte',t.adult],['enfant',t.child],...(s.subject==='self'?[]:[['nourrisson',t.baby]])].map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>{[...(s.subject==='other'?[['consciousness',t.conscious]]:[]),['breathing_normal',s.subject==='self'?c.selfBreathing:t.breathing]].map(([key,label])=><label key={key}>{label}<select value={obs[key]} onChange={e=>setObs({...obs,[key]:e.target.value})}><option value="inconnu">{t.unknown}</option><option value="oui">{t.yes}</option><option value="non">{t.no}</option></select></label>)}</div><label>{t.input}<input value={obs.circumstances} maxLength={250} onChange={e=>setObs({...obs,circumstances:e.target.value})}/></label><button className="secondary" disabled={busy||recording} onClick={saveObs}>{t.save}</button></section>
      <section className="panel"><div className="panel-top"><h2>{t.gps}</h2><button className="secondary" disabled={busy||recording} onClick={gps}>{voiceCopy.locate}</button></div>{s.location&&<p className="position">{s.location.latitude!=null?Number(s.location.latitude).toFixed(5)+', '+Number(s.location.longitude).toFixed(5):''} {s.location.landmark}</p>}{gpsStatus&&<small className="muted" role="status">{gpsStatus}</small>}<form className="position-form" onSubmit={e=>{e.preventDefault();savePosition()}}><input aria-label={t.landmark} placeholder={t.landmark} value={landmark} maxLength={250} onChange={e=>setLandmark(e.target.value)}/><button className="secondary" disabled={busy||recording||!landmark.trim()}>{t.save}</button></form></section>
      <section className="panel report-panel" aria-label={c.report}>
        <div className="report-heading"><img src="/medai-192.png" alt="" className="report-logo"/><h2>{c.report}</h2></div>
        <p className="muted">{c.reportInfo}</p>
        {report&&<pre className="report-preview">{reportText(report)}</pre>}
        <div className="report-actions">
          <button className="secondary" disabled={busy||recording||reportBusy} onClick={()=>report?setReport(null):fetchReport()}>{report?(lang==='fr'?'Masquer':lang==='ar'?'إخفاء':'خبي'):c.readReport}</button>
          <button className="primary report-download" disabled={busy||recording||reportBusy} onClick={()=>fetchReport(true)}>{reportBusy?c.reportBusy:c.download}</button>
        </div>
        {reportError&&<p className="report-error" role="alert">{reportError}</p>}
        <small className="muted">{c.reportPrivacy}{account&&<> {rh.savedNotice}</>}</small>
      </section>
      <p className="muted finish-hint">{c.finishHint}</p>
      <button className="finish" onClick={close} disabled={busy||recording}>{t.finish}</button>
      </aside></div></>}
    </main><footer>MedAI 3.4.0 · ENSA Tanger</footer>
  </div></div>
}
export default App
