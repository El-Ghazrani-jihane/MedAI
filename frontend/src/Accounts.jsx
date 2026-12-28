import { useEffect, useState } from 'react'

const copy = {
  fr:{account:'Mon compte', login:'Se connecter', register:'Créer un compte', logout:'Se déconnecter', email:'Adresse e-mail', password:'Mot de passe (12 caractères minimum)', history:'Mes conversations', empty:'Aucune conversation enregistrée.', loading:'Chargement…', error:'Impossible de terminer cette action. Vérifiez vos identifiants ou réessayez.', consent:'Conserver cette conversation dans mon historique', privacy:'Facultatif : les messages peuvent contenir des données sensibles. N’indiquez pas de nom, adresse ou identifiant de patient. Les coordonnées GPS et les consignes cliniques ne sont pas archivées. Vous pouvez supprimer vos conversations.', archive:'Archive — lecture seule, ne pas utiliser comme consigne de secours.', delete:'Supprimer', confirm:'Supprimer définitivement cette conversation ?', back:'Retour à la liste', close:'Fermer', guest:'Continuer sans compte', active:'Terminez la session active avant de changer de compte.', failed:'Historique non enregistré ou incomplet. La session de secours reste disponible.', saved:'Historique enregistré dans votre compte', you:'Vous', assistant:'MedAI'},
  ar:{account:'حسابي',login:'تسجيل الدخول',register:'إنشاء حساب',logout:'تسجيل الخروج',email:'البريد الإلكتروني',password:'كلمة المرور (12 حرفًا على الأقل)',history:'محادثاتي',empty:'لا توجد محادثات محفوظة.',loading:'جارٍ التحميل…',error:'تعذر إتمام الطلب. تحقق من بيانات الدخول أو أعد المحاولة.',consent:'حفظ هذه المحادثة في سجلي',privacy:'اختياري: قد تحتوي الرسائل على بيانات حساسة. لا تذكر اسم المصاب أو عنوانه أو أي معرّف. لا تحفظ الإحداثيات أو التعليمات الطبية. يمكنك حذف محادثاتك.',archive:'أرشيف للقراءة فقط — لا تستخدمه كتعليمات إسعاف.',delete:'حذف',confirm:'هل تريد حذف هذه المحادثة نهائيًا؟',back:'العودة للقائمة',close:'إغلاق',guest:'المتابعة دون حساب',active:'أنهِ الجلسة الحالية قبل تغيير الحساب.',failed:'السجل غير محفوظ أو غير مكتمل. جلسة الإسعاف متاحة.',saved:'المحادثة محفوظة في حسابك',you:'أنت',assistant:'MedAI'},
  darija:{account:'الحساب ديالي',login:'دخول',register:'فتح حساب',logout:'خروج',email:'الإيميل',password:'كلمة السر (12 حرف على الأقل)',history:'المحادثات ديالي',empty:'ما كايناش محادثات مسجلة.',loading:'تسنى…',error:'ما قدرناش نكملو الطلب. راجع المعلومات ولا عاود جرب.',consent:'سجل هاد المحادثة فالسجل ديالي',privacy:'اختياري: الرسائل تقدر تكون فيها معلومات حساسة. ما تكتبش الاسم أو العنوان أو معلومات تعريفية ديال المصاب. الموقع والتعليمات الطبية ما كيتسجلوش. تقدر تحيد المحادثات.',archive:'أرشيف للقراءة فقط — ما تستعملوش كتعليمات للإسعاف.',delete:'حيد',confirm:'واش بغيتي تحيد هاد المحادثة نهائيا؟',back:'رجع للقائمة',close:'سد',guest:'كمل بلا حساب',active:'سالي الجلسة اللي خدامة قبل ما تبدل الحساب.',failed:'السجل ما تسجلش ولا ناقص. جلسة الإسعاف باقية خدامة.',saved:'المحادثة تسجلات فالحساب ديالك',you:'نتا',assistant:'MedAI'}
}

const authCopy = {
  fr:{loginTitle:'Connexion',registerTitle:'Inscription',optional:'Un compte vous permet de retrouver vos conversations. L’accès invité reste disponible sans inscription.',connected:'Compte connecté',confirmPassword:'Confirmer le mot de passe',mismatch:'Les mots de passe ne correspondent pas.',invalidForm:'Vérifiez l’adresse e-mail et le mot de passe (12 caractères minimum).',invalid:'Adresse e-mail ou mot de passe incorrect.',exists:'Ce compte existe peut-être déjà. Essayez de vous connecter.',limited:'Trop de tentatives. Réessayez dans un instant.',unavailable:'Le service de compte est indisponible. Vous pouvez continuer sans compte.',update:'L’interface et l’API ne sont pas à la même version. Actualisez MedAI après la mise à jour.'},
  ar:{loginTitle:'تسجيل الدخول',registerTitle:'إنشاء حساب',optional:'يتيح الحساب استرجاع محادثاتك. يمكنك المتابعة دون حساب.',connected:'الحساب متصل',confirmPassword:'تأكيد كلمة المرور',mismatch:'كلمتا المرور غير متطابقتين.',invalidForm:'تحقق من البريد وكلمة المرور (12 حرفًا على الأقل).',invalid:'البريد الإلكتروني أو كلمة المرور غير صحيحة.',exists:'قد يكون الحساب موجودًا بالفعل. حاول تسجيل الدخول.',limited:'محاولات كثيرة. حاول لاحقًا.',unavailable:'خدمة الحساب غير متاحة. يمكنك المتابعة دون حساب.',update:'إصدار الواجهة مختلف عن الخادم. حدّث MedAI.'},
  darija:{loginTitle:'دخول',registerTitle:'فتح حساب',optional:'الحساب كيخليك ترجع للمحادثات ديالك. تقدر تكمل بلا حساب.',connected:'الحساب داخل',confirmPassword:'أكد كلمة السر',mismatch:'كلمات السر ما متطابقاش.',invalidForm:'راجع الإيميل وكلمة السر (12 حرف على الأقل).',invalid:'الإيميل ولا كلمة السر ماشي صحيحة.',exists:'يمكن الحساب موجود. جرب تدخل.',limited:'محاولات كثيرة. تسنى شوية.',unavailable:'خدمة الحساب ما خداماش. تقدر تكمل بلا حساب.',update:'خاصك تحدث MedAI حيت الإصدار مختلف.'},
}
const archiveCopy={
  fr:{autoHistory:'Historique automatique actif · paramètres de confidentialité dans le menu',historyOff:'Historique désactivé',historyNotice:'Les nouvelles conversations avec un compte sont enregistrées automatiquement. Vous pouvez désactiver cette option dans le menu Confidentialité ou utiliser le mode invité.'},
  ar:{autoHistory:'الحفظ التلقائي نشط — إعدادات الخصوصية في القائمة',historyOff:'الحفظ غير نشط',historyNotice:'تُحفظ المحادثات الجديدة مع الحساب تلقائيًا. يمكنك تعطيل الحفظ في إعدادات الخصوصية أو استخدام وضع الضيف.'},
  darija:{autoHistory:'التسجيل التلقائي خدام — الخصوصية فالقائمة',historyOff:'التسجيل محبوس',historyNotice:'المحادثات الجديدة مع الحساب كتسجل تلقائيا. تقدر تحبس التسجيل من الخصوصية ولا تكمل بلا حساب.'},
}
export function accountLabels(lang){return {...copy[lang],...authCopy[lang],...archiveCopy[lang]}}
// Cookie HttpOnly prioritaire sur un nouveau navigateur ; jeton de session
// explicite pour les navigateurs intégrés qui refusent les cookies.
// Aucune sauvegarde de mot de passe ni de message dans le navigateur.
const KEY='medai.account.session'
let accountToken=''
try{accountToken=sessionStorage.getItem(KEY)||''}catch{}
function remember(token=''){accountToken=token;try{if(token)sessionStorage.setItem(KEY,token);else sessionStorage.removeItem(KEY)}catch{}}
export function accountAuthHeaders(){return accountToken?{Authorization:'Bearer '+accountToken}:{}}
export async function accountRequest(path, method='GET', body){
  const requestToken=accountToken
  const response=await fetch('/v1'+path,{method,headers:{'X-MedAI-Action':'1',...accountAuthHeaders(),...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store',credentials:'same-origin',signal:AbortSignal.timeout(12000)})
  if(!response.ok){
    if(path==='/accounts/me'&&response.status===401&&accountToken===requestToken)remember()
    throw Object.assign(new Error('account'),{status:response.status})
  }
  if(response.status===204){if(path==='/accounts/logout')remember();return null}
  if(!response.headers.get('content-type')?.includes('application/json'))throw Object.assign(new Error('version'),{status:404})
  const data=await response.json()
  if(path==='/accounts/register'||path==='/accounts/login'){
    if(!data.account_token)throw Object.assign(new Error('version'),{status:404})
    remember(data.account_token)
    // Confirme l'authentification par un second véritable appel API.
    return accountRequest('/accounts/me')
  }
  return data
}


const authUi={
  fr:{welcome:'Votre espace MedAI',loginIntro:'Retrouvez vos conversations de premiers secours.',registerIntro:'Créez votre espace personnel pour retrouver vos conversations.',newAccount:'Vous n’avez pas de compte ?',existing:'Vous avez déjà un compte ?',password:'Mot de passe',secure:'Espace personnel · Accès local',guestNote:'En cas d’urgence, accédez directement à l’assistance sans compte.',back:'Retour à MedAI',archiveError:'Impossible de charger cette conversation.'},
  ar:{welcome:'مساحتك في MedAI',loginIntro:'استرجع محادثات الإسعافات الأولية.',registerIntro:'أنشئ مساحتك الشخصية لاسترجاع المحادثات.',newAccount:'ليس لديك حساب؟',existing:'لديك حساب بالفعل؟',password:'كلمة المرور',secure:'مساحة شخصية · وصول محلي',guestNote:'في حالة الطوارئ، استخدم المساعدة مباشرة دون حساب.',back:'العودة إلى MedAI',archiveError:'تعذر تحميل المحادثة.'},
  darija:{welcome:'الفضاء ديالك فـ MedAI',loginIntro:'رجع للمحادثات ديال الإسعاف.',registerIntro:'فتح الحساب باش ترجع للمحادثات.',newAccount:'ما عندكش حساب؟',existing:'عندك حساب؟',password:'كلمة السر',secure:'فضاء شخصي · دخول محلي',guestNote:'فحالة الطوارئ، دخل للمساعدة بلا حساب.',back:'رجع لـ MedAI',archiveError:'ما قدرناش نحملو المحادثة.'}
}
export default function Accounts({lang,onAccount,onClose,initialMode='login'}){
  const t=accountLabels(lang), u=authUi[lang]
  const [mode,setMode]=useState(initialMode==='register'?'register':'login'), [email,setEmail]=useState(''), [password,setPassword]=useState('')
  const [confirmPassword,setConfirmPassword]=useState(''), [error,setError]=useState(''), [busy,setBusy]=useState(false)
  function switchMode(next){setMode(next);setPassword('');setConfirmPassword('');setError('')}
  async function submit(e){
    e.preventDefault();if(busy)return
    if(mode==='register'&&password!==confirmPassword){setError(t.mismatch);return}
    setBusy(true);setError('')
    try{const user=await accountRequest('/accounts/'+mode,'POST',{email,password});onAccount(user)}
    catch(e){setError(({401:t.invalid,403:t.unavailable,404:t.update,409:t.exists,422:t.invalidForm,429:t.limited,503:t.unavailable})[e?.status]||t.unavailable)}
    finally{setBusy(false)}
  }
  return <main className="auth-screen" dir={lang==='fr'?'ltr':'rtl'} lang={lang==='fr'?'fr':'ar'}>
    <div className="auth-visual" aria-hidden="true"><div className="auth-visual-brand"><img className="brand-mark medai-logo" src="/medai-192.png" alt="" aria-hidden="true"/> MedAI</div><div className="auth-art"><img src="/medai-512.png" alt="" /></div><div className="auth-visual-copy"><strong>{u.welcome}</strong><small>{u.secure}</small></div></div>
    <section className="auth-content" aria-label={t.account}>
      <button className="auth-back" type="button" disabled={busy} onClick={onClose}>← {u.back}</button>
      <div className="auth-form-wrap">
        <div className="auth-brand"><img className="brand-mark medai-logo" src="/medai-192.png" alt="" aria-hidden="true"/><strong>MedAI</strong></div>
        <h1>{mode==='register'?t.registerTitle:t.loginTitle}</h1>
        <p className="auth-intro">{mode==='register'?u.registerIntro:u.loginIntro}</p>
        {error&&<p className="error" role="alert">{error}</p>}
        <form className="account-form" onSubmit={submit}>
          <label>{t.email}<input type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)} /></label>
          <label>{mode==='register'?t.password:u.password}<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} minLength={12} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)}/></label>
          {mode==='register'&&<label>{t.confirmPassword}<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)}/></label>}
          {mode==='register'&&<p className="auth-privacy">{t.historyNotice}</p>}
          <button className="primary auth-submit" disabled={busy}>{busy?t.loading:mode==='login'?t.login:t.register}</button>
        </form>
        <p className="auth-switch">{mode==='login'?u.newAccount:u.existing} <button type="button" disabled={busy} onClick={()=>switchMode(mode==='login'?'register':'login')}>{mode==='login'?t.register:t.login}</button></p>
        <div className="auth-guest"><p>{u.guestNote}</p><button type="button" className="secondary" disabled={busy} onClick={onClose}>{t.guest}</button></div>
      </div>
    </section>
  </main>
}

export function ArchiveView({lang,id,onClose,onHistoryChanged}){
  const t=accountLabels(lang),u=authUi[lang]
  const [detail,setDetail]=useState(null),[error,setError]=useState(''),[busy,setBusy]=useState(true)
  useEffect(()=>{let live=true;accountRequest('/history/'+id).then(data=>{if(live)setDetail(data)}).catch(()=>{if(live)setError(u.archiveError)}).finally(()=>{if(live)setBusy(false)});return()=>{live=false}},[id,u.archiveError])
  async function remove(){if(busy||!window.confirm(t.confirm))return;setBusy(true);try{await accountRequest('/history/'+id,'DELETE');onHistoryChanged();onClose()}catch{setError(t.error);setBusy(false)}}
  return <section className="panel archive-view" aria-label={t.archive}>
    <div className="panel-top archive-top"><div><small>{t.history}</small><h2>{detail?.title||t.loading}</h2>{detail?.updated_at&&<small>{new Date(detail.updated_at).toLocaleString(lang==='fr'?'fr-FR':'ar-MA')}</small>}</div><button className="secondary" onClick={onClose}>{t.close}</button></div>
    <p className="archive-notice">{t.archive}</p>
    {error&&<p className="error" role="alert">{error}</p>}
    {detail&&<><div className="archive-messages">{detail.messages.map(m=><article key={m.sequence} className={'chat-turn '+m.role}><div className="turn-body"><div className="turn-name">{m.role==='user'?t.you:t.assistant}</div><div className="bubble">{m.content}</div></div></article>)}</div><button className="danger-link" disabled={busy} onClick={remove}>{t.delete}</button></>}
  </section>
}
