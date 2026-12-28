import { useEffect, useRef, useState } from 'react'
import { downloadPdf } from './reportFiles.js'
import { accountAuthHeaders } from './Accounts.jsx'
import { accountRequest } from './Accounts.jsx'

const labels={
  fr:{title:'Historique des bilans',back:'Retour au chatbot',file:'Nom du fichier',date:'Date de téléchargement',actions:'Actions',empty:'Aucun bilan téléchargé',emptyHint:'Vos prochains téléchargements apparaîtront ici.',note:'Retrouvez les copies privées de vos bilans. Vous pouvez les consulter ou les télécharger à nouveau.',guest:'En mode invité, les PDF restent disponibles dans cet onglet jusqu’au rechargement ou à la connexion.',remove:'Retirer de l’historique',confirm:'Supprimer cette copie de votre historique ? Le PDF déjà téléchargé sur votre appareil ne sera pas supprimé.',loading:'Chargement…',more:'Afficher plus',failed:'Impossible de charger l’historique. Réessayez.',removeFailed:'Impossible de retirer cette entrée.',retry:'Réessayer',logFailed:'Le fichier a été téléchargé, mais sa copie privée n’a pas pu être enregistrée.',pdf:'Rapport PDF',open:'Ouvrir le PDF',download:'Télécharger à nouveau',close:'Fermer le PDF',legacy:'Ancien bilan · PDF non archivé',legacyHint:'Ce fichier se trouve éventuellement dans vos anciens téléchargements.',viewError:'Impossible d’ouvrir le PDF. Réessayez.',savedNotice:'Avec votre compte, une copie chiffrée est aussi conservée localement dans votre historique.'},
  ar:{title:'سجل التقارير',back:'العودة إلى المحادثة',file:'اسم الملف',date:'تاريخ التنزيل',actions:'الإجراءات',empty:'لا توجد تقارير تم تنزيلها',emptyHint:'ستظهر التنزيلات القادمة هنا.',note:'يمكنك عرض نسخ تقاريرك الخاصة أو تنزيلها مرة أخرى.',guest:'في وضع الضيف تبقى ملفات PDF في هذه الصفحة حتى إعادة تحميلها أو تسجيل الدخول.',remove:'إزالة من السجل',confirm:'إزالة هذا العنصر من السجل؟ لن يُحذف ملف PDF من جهازك.',loading:'جارٍ التحميل…',more:'عرض المزيد',failed:'تعذر تحميل السجل. حاول مجددًا.',removeFailed:'تعذرت إزالة العنصر.',retry:'إعادة المحاولة',logFailed:'تم تنزيل الملف لكن تعذر حفظ نسخة خاصة في السجل.',pdf:'تقرير PDF',open:'افتح PDF',download:'إعادة التنزيل',close:'إغلاق PDF',legacy:'تقرير قديم · الملف غير محفوظ',legacyHint:'قد تجد الملف في التنزيلات السابقة.',viewError:'تعذر فتح PDF. حاول مجددًا.',savedNotice:'مع حسابك تُحفظ نسخة مشفرة محليًا في سجل التقارير.'},
  darija:{title:'سجل التقارير',back:'رجع للمحادثة',file:'اسم الملف',date:'وقت التحميل',actions:'الإجراءات',empty:'ما كاين حتى تقرير محمّل',emptyHint:'التقارير اللي غادي تحمّل غادي تبان هنا.',note:'تقدر تشوف التقارير الخاصة ديالك ولا تحمّلهم مرة أخرى.',guest:'بلا حساب، ملفات PDF كيبقاو فهاد الصفحة حتى تحدثها ولا تدخل للحساب.',remove:'حيد من السجل',confirm:'نحيدو هاد العنصر من السجل؟ PDF غادي يبقى فالجهاز.',loading:'كنحمّلو…',more:'شوف المزيد',failed:'ما قدرناش نجيبو السجل. عاود جرب.',removeFailed:'ما قدرناش نحيدو العنصر.',retry:'عاود جرب',logFailed:'الملف تحمّل ولكن النسخة الخاصة ما تسجلاتش.',pdf:'تقرير PDF',open:'حل PDF',download:'عاود حمّل',close:'سد PDF',legacy:'تقرير قديم · الملف ما تسجلش',legacyHint:'يمكن تلقى الملف فالتنزيلات القديمة.',viewError:'ما قدرناش نحلو PDF. عاود جرب.',savedNotice:'مع الحساب كتسجل نسخة مشفرة محليا فالسجل.'}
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
  const [preview,setPreview]=useState(null), [fileBusy,setFileBusy]=useState(false)
  const fileRequest=useRef(null), previewUrl=useRef(null)
  function closePreview(){fileRequest.current?.abort();fileRequest.current=null;setFileBusy(false);if(previewUrl.current)URL.revokeObjectURL(previewUrl.current);previewUrl.current=null;setPreview(null)}
  useEffect(()=>()=>{fileRequest.current?.abort();if(previewUrl.current)URL.revokeObjectURL(previewUrl.current)},[])
  async function openPdf(item,downloadOnly=false){
    if(fileBusy||!item.available)return
    closePreview();setFileBusy(true);setError('')
    const control=new AbortController();fileRequest.current=control
    try{
      let blob=item.blob
      if(account){
        const response=await fetch('/v1/reports/history/'+item.id+'/pdf',{headers:accountAuthHeaders(),credentials:  'same-origin',cache: 'no-store',signal:control.signal})
        if(!response.ok||!response.headers.get('content-type')?.includes('application/pdf'))throw Error()
        blob=await response.blob()
      }
      if(control.signal.aborted)return
      if(!blob)throw Error()
      if(downloadOnly)downloadPdf(blob,item.filename)
      else{const url=URL.createObjectURL(blob);previewUrl.current=url;setPreview({id:item.id,filename:item.filename,blob,url})}
    }catch{if(!control.signal.aborted)setError(t.viewError)}
    finally{if(fileRequest.current===control)setFileBusy(false)}
  }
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
    if(busy||fileBusy||!window.confirm(t.confirm))return
    if(preview?.id===id)closePreview()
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
    {preview&&<section className="pdf-preview-panel" aria-label={t.open}>
      <div className="pdf-preview-heading"><strong>{preview.filename}</strong><div><button className="secondary" onClick={()=>downloadPdf(preview.blob,preview.filename)}>{t.download}</button><button className="secondary" onClick={closePreview}>{t.close}</button></div></div>
      <iframe src={preview.url} title={preview.filename} className="saved-pdf-frame"/>
    </section>}
    <div className="reports-table-wrap">
      {rows.length===0?<div className="reports-empty" role="status"><span className="reports-empty-icon"><ReportIcon size={32}/></span>
        <h2>{busy?t.loading:error?t.failed:t.empty}</h2>{!busy&&!error&&<p>{t.emptyHint}</p>}
      </div>:<table className="reports-table"><thead><tr><th>{t.file}</th><th>{t.date}</th><th><span className="sr-only">{t.actions}</span></th></tr></thead>
        <tbody>{rows.map(item=><tr key={item.id}><td><div className="reports-file"><span className="pdf-file-icon" aria-hidden="true">PDF</span><span>
          {item.available?<button className="report-file-link" disabled={fileBusy} onClick={()=>openPdf(item)} title={t.open}>{item.filename}</button>:<strong title={item.filename}>MedAI - Bilan.pdf</strong>}
          <small title={!item.available?t.legacyHint:undefined}>{item.available?t.pdf:t.legacy}</small></span></div></td>
          <td><time dateTime={item.downloaded_at}>{dateFormat(item.downloaded_at,lang)}</time></td>
          <td><div className="reports-row-actions">
            {item.available&&<><button className="report-remove report-open" title={t.open} aria-label={t.open+' '+item.filename} disabled={fileBusy} onClick={()=>openPdf(item)}><svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M2 12s3.6-6 10-6 10 6 10 6-3.6 6-10 6-10-6-10-6Z"/><circle cx="12" cy="12" r="2.5"/></svg></button><button className="report-remove report-open" title={t.download} aria-label={t.download+' '+item.filename} disabled={fileBusy} onClick={()=>openPdf(item,true)}><svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3v12m-5-5 5 5 5-5M4 17v3h16v-3"/></svg></button></>}
            <button className="report-remove" disabled={busy||fileBusy} title={t.remove} aria-label={t.remove+' '+item.filename} onClick={()=>remove(item.id)}><svg aria-hidden="true" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round"><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3"/></svg></button>
          </div></td></tr>)}</tbody>
      </table>}
    </div>
    {account&&hasMore&&<button className="secondary reports-more" disabled={busy} onClick={()=>load(rows.length)}>{busy?t.loading:t.more}</button>}
  </section>
}
