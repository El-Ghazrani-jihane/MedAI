import { accountLabels } from './Accounts.jsx'
const words={
  fr:{menu:'Navigation',new:'Nouvelle conversation',newActive:'Terminer et ouvrir une conversation',recent:'Conversations récentes',guest:'Mode invité',settings:'Confidentialité',autosave:'Historique automatique',autosaveOn:'Les nouvelles discussions seront enregistrées dans votre compte.',autosaveOff:'Les nouvelles discussions ne seront pas enregistrées.',empty:'Aucune conversation',current:'Conversation en cours',open:'Ouvrir le menu',close:'Fermer le menu'},
  ar:{menu:'التنقل',new:'محادثة جديدة',newActive:'إنهاء وفتح محادثة جديدة',recent:'المحادثات الأخيرة',guest:'وضع الضيف',settings:'الخصوصية',autosave:'حفظ المحادثات تلقائيًا',autosaveOn:'ستُحفظ المحادثات الجديدة في حسابك.',autosaveOff:'لن تُحفظ المحادثات الجديدة.',empty:'لا توجد محادثات',current:'المحادثة الحالية',open:'فتح القائمة',close:'إغلاق القائمة'},
  darija:{menu:'القائمة',new:'محادثة جديدة',newActive:'سالي وبدا محادثة جديدة',recent:'المحادثات الأخيرة',guest:'بلا حساب',settings:'الخصوصية',autosave:'التسجيل التلقائي',autosaveOn:'المحادثات الجديدة غادي تسجل فالحساب.',autosaveOff:'المحادثات الجديدة ما غاديش تسجل.',empty:'ما كايناش محادثات',current:'المحادثة اللي خدامة',open:'حل القائمة',close:'سد القائمة'},
}
export function sidebarLabels(lang){return words[lang]}
export default function Sidebar({lang,account,items,active,disabled,onNew,onHistory,onLogin,onRegister,onLogout,saveHistory,onPreference,open,onClose,archiveId}){
  const t=words[lang],a=accountLabels(lang)
  return <aside className={'nav-sidebar '+(open?'sidebar-open':'')} aria-label={t.menu}>
    <div className="sidebar-brand"><span className="brand-mark" aria-hidden="true">✚</span><div><strong>MedAI</strong><small>ENSA Tanger</small></div><button className="sidebar-close" onClick={onClose} aria-label={t.close}>×</button></div>
    <button className="new-conversation" onClick={onNew} disabled={disabled}><span aria-hidden="true">＋</span>{active?t.newActive:t.new}</button>
    <nav className="sidebar-links">
      {active&&<div className="current-thread"><span className="live-dot" aria-hidden="true"/>{t.current}</div>}
      {account&&<button className="nav-action" disabled={disabled} onClick={()=>onHistory(null)}>▤ <span>{a.history}</span></button>}
    </nav>
    <div className="recent-heading">{t.recent}</div>
    <div className="sidebar-history">
      {account?items.length===0?<p>{t.empty}</p>:items.map(item=><button key={item.id} className={'history-link '+(archiveId===item.id?'selected':'')} disabled={disabled} onClick={()=>onHistory(item.id)} title={item.title}><span className="history-icon" aria-hidden="true">◷</span><span><strong>{item.title}</strong><small>{new Date(item.updated_at).toLocaleDateString(lang==='fr'?'fr-FR':'ar-MA')}</small></span></button>):<p>{a.optional}</p>}
    </div>
    <div className="sidebar-account">
      {account?<><details className="sidebar-settings"><summary>{t.settings}</summary><label className="toggle-row"><input type="checkbox" checked={saveHistory} onChange={e=>onPreference(e.target.checked)}/><span>{t.autosave}</span></label><p>{saveHistory?t.autosaveOn:t.autosaveOff}</p><p>{a.privacy}</p></details><div className="profile-row"><div className="profile-avatar" aria-hidden="true">{account.email.slice(0,1).toUpperCase()}</div><div><strong>{a.connected}</strong><small>{account.email}</small></div></div><button className="logout-button" disabled={disabled} onClick={onLogout}><span aria-hidden="true">↪</span>{a.logout}</button></>:<><div className="profile-row"><div className="profile-avatar" aria-hidden="true">○</div><div><strong>{t.guest}</strong><small>{a.account}</small></div></div><button className="sidebar-login" disabled={disabled} onClick={onLogin}>{a.login}</button><button className="sidebar-register" disabled={disabled} onClick={onRegister}>{a.register}</button></>}
    </div>
  </aside>
}
