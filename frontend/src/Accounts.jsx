import { useEffect, useRef, useState } from 'react'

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
  const response=await fetch('/v1'+path,{method,headers:{'X-MedAI-Action':'1',...accountAuthHeaders(),...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store',credentials:'same-origin',signal:AbortSignal.timeout(12000)})
  if(!response.ok){
    if(path==='/accounts/me'&&response.status===401)remember()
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

export default function Accounts({lang,account,onAccount,active,onClose,initialMode='login',initialArchive=null,onLogout,onHistoryChanged}){
  const t=accountLabels(lang)
  const [mode,setMode]=useState(initialMode==='register'?'register':'login'), [email,setEmail]=useState(''), [password,setPassword]=useState('')
  const [confirmPassword,setConfirmPassword]=useState('')
  const panel=useRef(null)
  useEffect(()=>{panel.current?.scrollIntoView({block:'start',behavior:'smooth'});panel.current?.querySelector('input')?.focus({preventScroll:true})},[])
  const [items,setItems]=useState([]), [detail,setDetail]=useState(null), [error,setError]=useState(false), [busy,setBusy]=useState(false)
  useEffect(()=>{
    let current=true
    setDetail(null);setItems([]);setError('')
    if(account){setBusy(true);accountRequest('/history').then(async data=>{if(current)setItems(data);if(initialArchive){const archive=await accountRequest('/history/'+initialArchive);if(current)setDetail(archive)}}).catch(e=>{if(current)setError(errorText(e))}).finally(()=>{if(current)setBusy(false)})}
    return ()=>{current=false}
  },[account])
  function errorText(e){return ({401:t.invalid,403:t.unavailable,404:t.update,409:t.exists,422:t.invalidForm,429:t.limited,503:t.unavailable})[e?.status]||t.unavailable}
  async function run(fn){if(busy)return;setBusy(true);setError('');try{await fn()}catch(e){setError(errorText(e))}finally{setBusy(false)}}
  async function submit(e){e.preventDefault();if(mode==='register'&&password!==confirmPassword){setError(t.mismatch);return}await run(async()=>{const user=await accountRequest('/accounts/'+mode,'POST',{email,password});setEmail('');setPassword('');setConfirmPassword('');onAccount(user)})}
  async function remove(id){if(!window.confirm(t.confirm))return;await run(async()=>{await accountRequest('/history/'+id,'DELETE');setItems(list=>list.filter(item=>item.id!==id));setDetail(null);onHistoryChanged?.()})}
  return <section className="panel account-panel" ref={panel} aria-label={t.account}>
    <div className="panel-top"><h2>{account?t.history:mode==='register'?t.registerTitle:t.loginTitle}</h2><button type="button" className="secondary" onClick={onClose}>{t.close}</button></div>
    {error&&<p className="error" role="alert">{error}</p>}
    {account?<><div className="account-row"><span>{account.email}</span><button className="secondary" disabled={busy} onClick={onLogout}>{t.logout}</button></div>
    {active&&<small className="muted">{t.active}</small>}
    {detail?<div className="archive-view"><button className="secondary" onClick={()=>setDetail(null)}>{t.back}</button><h3>{detail.title}</h3><p className="archive-notice">{t.archive}</p><div className="archive-messages">{detail.messages.map(m=><article key={m.sequence} className={'archive-message '+m.role}><strong>{m.role==='user'?t.you:t.assistant}</strong><p>{m.content}</p></article>)}</div><button className="danger-link" disabled={busy} onClick={()=>remove(detail.id)}>{t.delete}</button></div>:<div className="archive-list">{busy?<p>{t.loading}</p>:items.length===0?<p className="muted">{t.empty}</p>:items.map(item=><div className="archive-item" key={item.id}><button className="archive-open" disabled={busy} onClick={()=>run(async()=>setDetail(await accountRequest('/history/'+item.id)))}><strong>{item.title}</strong><small>{new Date(item.updated_at).toLocaleString(lang==='fr'?'fr-FR':'ar-MA')}</small></button><button className="danger-link" disabled={busy} onClick={()=>remove(item.id)}>{t.delete}</button></div>)}</div>}</>:
    <><p className="account-description">{t.optional}</p><p className="privacy-notice">{t.historyNotice}</p><div className="account-tabs"><button className={mode==='login'?'primary':'secondary'} onClick={()=>{setMode('login');setConfirmPassword('');setError('')}}>{t.login}</button><button className={mode==='register'?'primary':'secondary'} onClick={()=>{setMode('register');setConfirmPassword('');setError('')}}>{t.register}</button></div>
    {active?<p className="muted">{t.active}</p>:<form className="account-form" onSubmit={submit}><label>{t.email}<input type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)}/></label><label>{t.password}<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} minLength={12} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)}/></label>{mode==='register'&&<label>{t.confirmPassword}<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={confirmPassword} onChange={e=>setConfirmPassword(e.target.value)}/></label>}<button className="primary" disabled={busy}>{busy?t.loading:mode==='login'?t.login:t.register}</button><button type="button" className="secondary" onClick={onClose}>{t.guest}</button></form>}</>}
  </section>
}
