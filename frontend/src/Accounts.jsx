import { useEffect, useState } from 'react'

const copy = {
  fr:{account:'Mon compte', login:'Se connecter', register:'Créer un compte', logout:'Se déconnecter', email:'Adresse e-mail', password:'Mot de passe (12 caractères minimum)', history:'Mes conversations', empty:'Aucune conversation enregistrée.', loading:'Chargement…', error:'Impossible de terminer cette action. Vérifiez vos identifiants ou réessayez.', consent:'Conserver cette conversation dans mon historique', privacy:'Facultatif : les messages peuvent contenir des données sensibles. N’indiquez pas de nom, adresse ou identifiant de patient. Les coordonnées GPS et les consignes cliniques ne sont pas archivées. Vous pouvez supprimer vos conversations.', archive:'Archive — lecture seule, ne pas utiliser comme consigne de secours.', delete:'Supprimer', confirm:'Supprimer définitivement cette conversation ?', back:'Retour à la liste', close:'Fermer', guest:'Continuer sans compte', active:'Terminez la session active avant de changer de compte.', failed:'Historique non enregistré ou incomplet. La session de secours reste disponible.', saved:'Historique enregistré dans votre compte', you:'Vous', assistant:'MedAI'},
  ar:{account:'حسابي',login:'تسجيل الدخول',register:'إنشاء حساب',logout:'تسجيل الخروج',email:'البريد الإلكتروني',password:'كلمة المرور (12 حرفًا على الأقل)',history:'محادثاتي',empty:'لا توجد محادثات محفوظة.',loading:'جارٍ التحميل…',error:'تعذر إتمام الطلب. تحقق من بيانات الدخول أو أعد المحاولة.',consent:'حفظ هذه المحادثة في سجلي',privacy:'اختياري: قد تحتوي الرسائل على بيانات حساسة. لا تذكر اسم المصاب أو عنوانه أو أي معرّف. لا تحفظ الإحداثيات أو التعليمات الطبية. يمكنك حذف محادثاتك.',archive:'أرشيف للقراءة فقط — لا تستخدمه كتعليمات إسعاف.',delete:'حذف',confirm:'هل تريد حذف هذه المحادثة نهائيًا؟',back:'العودة للقائمة',close:'إغلاق',guest:'المتابعة دون حساب',active:'أنهِ الجلسة الحالية قبل تغيير الحساب.',failed:'السجل غير محفوظ أو غير مكتمل. جلسة الإسعاف متاحة.',saved:'المحادثة محفوظة في حسابك',you:'أنت',assistant:'MedAI'},
  darija:{account:'الحساب ديالي',login:'دخول',register:'فتح حساب',logout:'خروج',email:'الإيميل',password:'كلمة السر (12 حرف على الأقل)',history:'المحادثات ديالي',empty:'ما كايناش محادثات مسجلة.',loading:'تسنى…',error:'ما قدرناش نكملو الطلب. راجع المعلومات ولا عاود جرب.',consent:'سجل هاد المحادثة فالسجل ديالي',privacy:'اختياري: الرسائل تقدر تكون فيها معلومات حساسة. ما تكتبش الاسم أو العنوان أو معلومات تعريفية ديال المصاب. الموقع والتعليمات الطبية ما كيتسجلوش. تقدر تحيد المحادثات.',archive:'أرشيف للقراءة فقط — ما تستعملوش كتعليمات للإسعاف.',delete:'حيد',confirm:'واش بغيتي تحيد هاد المحادثة نهائيا؟',back:'رجع للقائمة',close:'سد',guest:'كمل بلا حساب',active:'سالي الجلسة اللي خدامة قبل ما تبدل الحساب.',failed:'السجل ما تسجلش ولا ناقص. جلسة الإسعاف باقية خدامة.',saved:'المحادثة تسجلات فالحساب ديالك',you:'نتا',assistant:'MedAI'}
}

export function accountLabels(lang){return copy[lang]}
export async function accountRequest(path, method='GET', body){
  const response=await fetch('/v1'+path,{method,headers:{'X-MedAI-Action':'1',...(body?{'Content-Type':'application/json'}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store',credentials:'same-origin'})
  if(!response.ok)throw Object.assign(new Error('account'),{status:response.status})
  return response.status===204?null:response.json()
}

export default function Accounts({lang,account,onAccount,active,onClose}){
  const t=copy[lang]
  const [mode,setMode]=useState('login'), [email,setEmail]=useState(''), [password,setPassword]=useState('')
  const [items,setItems]=useState([]), [detail,setDetail]=useState(null), [error,setError]=useState(false), [busy,setBusy]=useState(false)
  useEffect(()=>{
    let current=true
    setDetail(null);setItems([]);setError(false)
    if(account){setBusy(true);accountRequest('/history').then(data=>{if(current)setItems(data)}).catch(()=>{if(current)setError(true)}).finally(()=>{if(current)setBusy(false)})}
    return ()=>{current=false}
  },[account])
  async function run(fn){if(busy)return;setBusy(true);setError(false);try{await fn()}catch{setError(true)}finally{setBusy(false)}}
  async function submit(e){e.preventDefault();await run(async()=>{const user=await accountRequest('/accounts/'+mode,'POST',{email,password});onAccount(user);setEmail('');setPassword('')})}
  async function remove(id){if(!window.confirm(t.confirm))return;await run(async()=>{await accountRequest('/history/'+id,'DELETE');setItems(list=>list.filter(item=>item.id!==id));setDetail(null)})}
  return <section className="panel account-panel" aria-label={t.account}>
    <div className="panel-top"><h2>{account?t.history:t.account}</h2><button type="button" className="secondary" onClick={onClose}>{t.close}</button></div>
    {error&&<p className="error" role="alert">{t.error}</p>}
    {account?<><div className="account-row"><span>{account.email}</span><button className="secondary" disabled={active||busy} onClick={()=>run(async()=>{await accountRequest('/accounts/logout','POST');onAccount(null);setDetail(null)})}>{t.logout}</button></div>
    {active&&<small className="muted">{t.active}</small>}
    {detail?<div className="archive-view"><button className="secondary" onClick={()=>setDetail(null)}>{t.back}</button><h3>{detail.title}</h3><p className="archive-notice">{t.archive}</p><div className="archive-messages">{detail.messages.map(m=><article key={m.sequence} className={'archive-message '+m.role}><strong>{m.role==='user'?t.you:t.assistant}</strong><p>{m.content}</p></article>)}</div><button className="danger-link" disabled={busy} onClick={()=>remove(detail.id)}>{t.delete}</button></div>:<div className="archive-list">{busy?<p>{t.loading}</p>:items.length===0?<p className="muted">{t.empty}</p>:items.map(item=><div className="archive-item" key={item.id}><button className="archive-open" disabled={busy} onClick={()=>run(async()=>setDetail(await accountRequest('/history/'+item.id)))}><strong>{item.title}</strong><small>{new Date(item.updated_at).toLocaleString(lang==='fr'?'fr-FR':'ar-MA')}</small></button><button className="danger-link" disabled={busy} onClick={()=>remove(item.id)}>{t.delete}</button></div>)}</div>}</>:
    <><div className="account-tabs"><button className={mode==='login'?'primary':'secondary'} onClick={()=>{setMode('login');setError(false)}}>{t.login}</button><button className={mode==='register'?'primary':'secondary'} onClick={()=>{setMode('register');setError(false)}}>{t.register}</button></div>
    {active?<p className="muted">{t.active}</p>:<form className="account-form" onSubmit={submit}><label>{t.email}<input type="email" autoComplete="email" required maxLength={254} value={email} onChange={e=>setEmail(e.target.value)}/></label><label>{t.password}<input type="password" autoComplete={mode==='login'?'current-password':'new-password'} minLength={12} maxLength={128} required value={password} onChange={e=>setPassword(e.target.value)}/></label><button className="primary" disabled={busy}>{busy?t.loading:mode==='login'?t.login:t.register}</button><button type="button" className="secondary" onClick={onClose}>{t.guest}</button></form>}</>}
  </section>
}
