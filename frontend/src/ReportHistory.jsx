import { useEffect, useRef, useState } from 'react'
import { accountRequest } from './Accounts.jsx'

const labels={
  fr:{title:'Historique des bilans',back:'Retour au chatbot',file:'Nom du fichier',date:'Date de téléchargement',actions:'Actions',empty:'Aucun bilan téléchargé',emptyHint:'Vos prochains téléchargements apparaîtront ici.',note:'Le PDF reste dans les téléchargements de votre appareil. Seuls son nom et la date du téléchargement sont enregistrés dans votre compte.',guest:'En mode invité, seuls le nom et la date sont conservés dans cet onglet jusqu’au rechargement ou à la connexion.',remove:'Retirer de l’historique',confirm:'Retirer cette entrée de l’historique ? Le fichier PDF sur votre appareil ne sera pas supprimé.',loading:'Chargement…',more:'Afficher plus',failed:'Impossible de charger l’historique. Réessayez.',removeFailed:'Impossible de retirer cette entrée.',retry:'Réessayer',logFailed:'Le fichier a été téléchargé, mais son nom n’a pas pu être enregistré dans l’historique.',pdf:'Rapport PDF'},
  ar:{title:'سجل التقارير',back:'العودة إلى المحادثة',file:'اسم الملف',date:'تاريخ التنزيل',actions:'الإجراءات',empty:'لا توجد تقارير تم تنزيلها',emptyHint:'ستظهر التنزيلات القادمة هنا.',note:'يبقى ملف PDF في تنزيلات جهازك. يُحفظ اسم الملف وتاريخ التنزيل فقط في حسابك.',guest:'في وضع الضيف يبقى اسم الملف والتاريخ في هذه الصفحة حتى إعادة تحميلها أو تسجيل الدخول.',remove:'إزالة من السجل',confirm:'إزالة هذا العنصر من السجل؟ لن يُحذف ملف PDF من جهازك.',loading:'جارٍ التحميل…',more:'عرض المزيد',failed:'تعذر تحميل السجل. حاول مجددًا.',removeFailed:'تعذرت إزالة العنصر.',retry:'إعادة المحاولة',logFailed:'تم تنزيل الملف لكن تعذر حفظ اسمه في السجل.',pdf:'تقرير PDF'},
  darija:{title:'سجل التقارير',back:'رجع للمحادثة',file:'اسم الملف',date:'وقت التحميل',actions:'الإجراءات',empty:'ما كاين حتى تقرير محمّل',emptyHint:'التقارير اللي غادي تحمّل غادي تبان هنا.',note:'PDF كيبقى فالتنزيلات ديال الجهاز. غير الاسم والوقت كيتسجلو فالحساب.',guest:'بلا حساب، غير الاسم والوقت كيبقاو فهاد الصفحة حتى تحدثها ولا تدخل للحساب.',remove:'حيد من السجل',confirm:'نحيدو هاد العنصر من السجل؟ PDF غادي يبقى فالجهاز.',loading:'كنحمّلو…',more:'شوف المزيد',failed:'ما قدرناش نجيبو السجل. عاود جرب.',removeFailed:'ما قدرناش نحيدو العنصر.',retry:'عاود جرب',logFailed:'الملف تحمّل ولكن الاسم ما تسجلش فالسجل.',pdf:'تقرير PDF'}
}
export const reportHistoryLabels=lang=>labels[lang]

export function ReportIcon({size=22}){
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round"><path d="M13 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h6M13 3v5a1 1 0 0 0 1 1h5M13 3l6 6v3"/><path d="M8 12h4M8 16h2"/><circle cx="17.5" cy="17.5" r="5"/><path d="M17.5 15v2.8l1.7 1"/></svg>
}
const dateFormat=(value,lang)=>new Intl.DateTimeFormat(lang==='fr'?'fr-FR':'ar-MA',{dateStyle:'long',timeStyle:'short'}).format(new Date(value))
export default function ReportHistory({lang,account,guestItems,onRemoveGuest,refresh,onBack}){
  const t=labels[lang]
  const [items,setItems]=useState([]),[hasMore,setHasMore]=useState(false),[busy,setBusy]=useState(!!account),[error,setError]=useState(''),[retry,setRetry]=useState(0)
  const sequence=useRef(0),heading=useRef(null)
  useEffect(()=>{heading.current?.focus()},[])
  async function load(offset=0){
    const attempt=++sequence.current
    setBusy(true);setError('')
    try{
      const result=await accountRequest('/reports/history?limit=50&offset='+offset)
      if(sequence.current!==attempt)return
      setItems(old=>offset?[...old,...result.items.filter(next=>!old.some(i=>i.id===next.id))]:result.items)
      setHasMore(result.has_more)
    }catch{if(sequence.current===attempt)setError(t.failed)}
    finally{if(sequence.current===attempt)setBusy(false)}
  }
  useEffect(()=>{
    if(account)load()
    return()=>{sequence.current++}
  },[account?.email,refresh,retry])
  async function remove(id){
    if(busy||!window.confirm(t.confirm))return
    if(!account){onRemoveGuest(id);return}
    const attempt=++sequence.current
    setBusy(true);setError('')
    try{
      await accountRequest('/reports/history/'+id,'DELETE')
      if(sequence.current===attempt)await load(0)
    }catch{if(sequence.current===attempt){setError(t.removeFailed);setBusy(false)}}
  }
  const rows=account?items:guestItems
  return <section className="reports-page" aria-labelledby="reports-title">
    <div className="reports-page-heading">
      <div className="reports-title"><span className="reports-heading-icon"><ReportIcon size={28}/></span><h1 id="reports-title" tabIndex={-1} ref={heading}>{t.title}</h1></div>
      <button className="secondary reports-back" onClick={onBack}>{lang==='fr'?'←':'→'} {t.back}</button>
    </div>
    <p className="reports-note">{account?t.note:t.guest}</p>
    {error&&<div className="reports-error" role="alert"><p>{error}</p><button className="secondary" disabled={busy} onClick={()=>setRetry(v=>v+1)}>{t.retry}</button></div>}
    <div className="reports-table-wrap">
      {rows.length===0?<div className="reports-empty" role="status"><span className="reports-empty-icon"><ReportIcon size={32}/></span>
        <h2>{busy?t.loading:error?t.failed:t.empty}</h2>{!busy&&!error&&<p>{t.emptyHint}</p>}
      </div>:<table className="reports-table"><thead><tr><th>{t.file}</th><th>{t.date}</th><th><span className="sr-only">{t.actions}</span></th></tr></thead>
        <tbody>{rows.map(item=><tr key={item.id}><td><div className="reports-file"><span className="pdf-file-icon" aria-hidden="true">PDF</span><span><strong dir="ltr">{item.filename}</strong><small>{t.pdf}</small></span></div></td><td><time dateTime={item.downloaded_at}>{dateFormat(item.downloaded_at,lang)}</time></td><td><button className="report-remove" disabled={busy} title={t.remove} aria-label={t.remove+' '+item.filename} onClick={()=>remove(item.id)}><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg></button></td></tr>)}</tbody>
      </table>}
    </div>
    {account&&hasMore&&<button className="secondary reports-more" disabled={busy} onClick={()=>load(rows.length)}>{busy?t.loading:t.more}</button>}
  </section>
}
