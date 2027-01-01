import {useEffect,useRef,useState} from 'react'
import {trainingCases,trainingSources} from './trainingCases.js'
import {newLearningDialogue,selectLearningCase,learningMessage} from './learningDialogue.js'
import './Training.css'

function LearningSources({ids}){
  return <div className="learning-sources"><span>Sources officielles</span>{ids.map(id=>{
    const r=trainingSources[id]
    return <a key={id} href={r.url} target="_blank" rel="noopener noreferrer"><strong>{r.name}</strong> · {r.title} — {r.detail} ↗</a>
  })}</div>
}

export default function LearningChat({initialPrompt='',onExit}){
  const [dialogue,setDialogue]=useState(()=>initialPrompt?learningMessage(newLearningDialogue(),initialPrompt):newLearningDialogue())
  const [text,setText]=useState('')
  const chatRef=useRef(null)
  const current=trainingCases.find(c=>c.id===dialogue.caseId)
  const progressing=current&&!dialogue.paused&&!dialogue.done
  useEffect(()=>{const el=chatRef.current;if(el)el.scrollTop=el.scrollHeight},[dialogue.messages.length])
  function send(value){
    if(!value.trim())return
    setDialogue(old=>learningMessage(old,value))
    setText('')
  }
  return <section className="learning-layout" dir="ltr" lang="fr" aria-label="Chat d’apprentissage">
    <aside className="panel learning-sidebar">
      <h2>Apprentissage</h2>
      <p className="learning-muted">Cas fictifs — adultes</p>
      <div className="learning-cases">{trainingCases.map(c=><button type="button" key={c.id} aria-pressed={dialogue.caseId===c.id&&!dialogue.paused} className="learning-case" onClick={()=>{setDialogue(old=>selectLearningCase(old,c.id));setText('')}}><span>{c.title}</span><small>{c.steps.length} étapes</small></button>)}</div>
      <div className="learning-limit"><strong>Pas un mode clinique</strong><p>Les réponses sont des reformulations pédagogiques de documents publics. Elles ne sont pas adaptées à un patient réel.</p></div>
      <button type="button" className="secondary learning-exit" onClick={onExit}>Retour à l’assistance</button>
    </aside>
    <div className="panel chat learning-chat">
      <div className="chat-head"><div><h2>Conversation avec MedAI</h2><small>Réponses documentées · Français</small></div><span className="learning-badge">Simulation</span></div>
      <div className="learning-notice" role="note"><strong>Exercices fictifs uniquement.</strong> En cas d’urgence réelle, appelez les secours et suivez leurs instructions. Aucun bilan médical n’est créé ici.</div>
      <div className="chat-history learning-history" ref={chatRef} role="log" aria-live="polite" aria-label="Conversation pédagogique">
        {dialogue.messages.map((m,i)=><div key={i} className={'chat-turn '+m.role}>
          {m.role==='assistant'&&<img className="avatar medai-logo" src="/medai-192.png" alt="" />}
          <div className="turn-body"><div className="turn-name">{m.role==='user'?'Vous':'MedAI · Apprentissage'}</div><div className={'bubble'+(m.safety?' learning-safety':'')}>
            {m.title&&<div className="learning-answer-heading">{m.step&&<span>Étape {m.step}/{m.total}</span>}<strong>{m.title}</strong></div>}
            <p>{m.text}</p>
            {m.scope&&<p className="learning-scope">{m.scope}</p>}
            {m.detail&&<details className="learning-detail"><summary>Explication complémentaire</summary><p>{m.detail}</p></details>}
            {m.sourceIds&&<LearningSources ids={m.sourceIds}/>}
          </div></div>
        </div>)}
      </div>
      <div className="chat-bottom">
        {progressing&&<div className="choices"><button type="button" className="primary" onClick={()=>send('Étape suivante')}>{dialogue.index===current.steps.length-1?'Terminer l’exercice':'Étape suivante'}</button><button type="button" className="secondary" onClick={()=>send('Répéter')}>Répéter</button></div>}
        <form className="composer" onSubmit={e=>{e.preventDefault();send(text)}}><textarea aria-label="Message d’apprentissage" placeholder="Ex. Je veux apprendre le massage cardiaque" value={text} maxLength={500} onChange={e=>setText(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();send(text)}}}/><div><small className="muted">Apprentissage uniquement · Pas de données de patient</small><button className="primary" disabled={!text.trim()}>Envoyer ↑</button></div></form>
        <small className="muted">Les messages de cet exercice restent dans la page et ne sont pas envoyés à l’API, à Qdrant ou au LLM.</small>
      </div>
    </div>
  </section>
}
