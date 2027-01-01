import { useState } from 'react'
import { trainingCases, trainingSources, advanceTraining } from './trainingCases.js'
import './Training.css'

function CaseIcon({name}) {
  const paths = {
    heart: <><path d="M20.8 8.6c0 4.5-8.8 10-8.8 10S3.2 13.1 3.2 8.6A4.7 4.7 0 0 1 12 6.3a4.7 4.7 0 0 1 8.8 2.3Z"/><path d="M3 12h4l2-3 3 5 2-3h6"/></>,
    air: <><path d="M12 3v8m0 0c-2-4-3-5-5-5-3 0-4 5-4 9 0 3 2 4 4 3l3-1V9m2 2c2-4 3-5 5-5 3 0 4 5 4 9 0 3-2 4-4 3l-3-1V9"/></>,
    drop: <path d="M12 3C9 8 5 12 5 16a7 7 0 0 0 14 0c0-4-4-8-7-13Z"/>,
    flame: <path d="M12 3c3 5-1 7 3 10 1-2 2-3 2-3 3 3 4 7 1 10-3 3-9 3-12-1-4-5 2-10 6-16Z"/>,
    position: <><circle cx="6" cy="7" r="2.5"/><path d="M8 10l6 4 4-3 3 5M5 11l-1 5h9l5 3m-16 0h20"/></>,
    brain: <><path d="M12 4a4 4 0 0 0-6 3c-3 0-5 5-2 7-1 4 3 6 6 5m2-15a4 4 0 0 1 6 3c3 0 5 5 2 7 1 4-3 6-6 5M12 4v16M7 9l2 2m8-2-2 2M7 16l2-2m8 2-2-2"/></>,
  }
  return <svg aria-hidden="true" width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>
}

function SourceLinks({ids}) {
  return <ul className="training-source-list">{ids.map(id=>{
    const s=trainingSources[id]
    return <li key={id}><a href={s.url} target="_blank" rel="noopener noreferrer"><strong>{s.name}</strong><span>{s.title} · {s.detail}</span><span className="training-external" aria-hidden="true">↗</span></a></li>
  })}</ul>
}

export default function Training() {
  const [selected,setSelected]=useState(null)
  const [index,setIndex]=useState(0)
  const [revealed,setRevealed]=useState(false)
  const [finished,setFinished]=useState(false)
  const selectedCase=trainingCases.find(c=>c.id===selected)
  const step=selectedCase?.steps[index]
  function choose(id){setSelected(id);setIndex(0);setRevealed(false);setFinished(false)}
  function next(){
    const newIndex=advanceTraining(selected,index)
    if(newIndex===null)setFinished(true)
    else{setIndex(newIndex);setRevealed(false)}
  }
  return <div className="training-shell" lang="fr" dir="ltr">
    <header className="training-top"><a href="/" className="training-brand"><img src="/medai-192.png" alt="" width="43" height="43"/><div><strong>MedAI</strong><span>Formation aux premiers secours</span></div></a><a href="/" className="training-back">← Retour à MedAI</a></header>
    <main className="training-main">
      <div className="training-notice" role="note"><strong>Simulation pédagogique uniquement</strong><span>Cas fictifs, pas une consultation ni un guidage clinique validé. En situation réelle, appelez immédiatement les secours et suivez leurs instructions. Ne pratiquez pas les gestes sur une personne pour vous entraîner.</span></div>
      <div className="training-layout">
        <aside className="training-nav"><h2>Scénarios adultes</h2><p>Sélectionnez un exercice fictif.</p>{trainingCases.map(c=><button type="button" className="training-case" key={c.id} aria-pressed={selected===c.id} onClick={()=>choose(c.id)}><span className="training-case-icon"><CaseIcon name={c.icon}/></span><span>{c.title}<small>{c.steps.length} étapes d’apprentissage</small></span></button>)}</aside>
        <section className="training-content" aria-label="Exercice de formation">
          {!selectedCase?<div className="training-empty"><span className="training-label">Apprendre les gestes de secours</span><h1>Six situations, des réponses sourcées.</h1><p>Explorez des exercices fictifs tirés de recommandations officielles. Pour chaque étape, retrouvez la réponse pédagogique et la référence d’origine.</p><div className="training-intro-grid"><div><strong>Contenu fixe</strong><p>Aucune génération par un modèle de langage.</p></div><div><strong>Sources traçables</strong><p>ERC, Croix-Rouge, NHS et American Stroke Association.</p></div></div><button className="training-primary" onClick={()=>choose('arret_cardiaque')}>Commencer un exercice</button></div>:
          <><div className="training-case-header"><div className="training-case-icon training-large-icon"><CaseIcon name={selectedCase.icon}/></div><div><span className="training-label">Exercice fictif · Adulte</span><h1>{selectedCase.title}</h1></div></div><div className="training-fiction"><h2>Situation</h2><p>{selectedCase.description}</p><details><summary>Limites du cas</summary><p>{selectedCase.scope}</p></details></div>
            {finished?<div className="training-finish"><h2>Exercice terminé</h2><p>Vous avez consulté les {selectedCase.steps.length} étapes. Cela ne constitue ni une évaluation de compétences ni une certification de secourisme.</p><SourceLinks ids={[...new Set(selectedCase.steps.flatMap(s=>s.sources))]}/><button className="training-primary" onClick={()=>choose(selected)}>Revoir le parcours</button></div>:
            <><div className="training-progress"><span>Étape {index+1} sur {selectedCase.steps.length}</span><progress max={selectedCase.steps.length} value={index+1}/></div><div className="training-dialogue"><div className="training-question"><span className="training-label">Question pédagogique</span><h2>{step.title}</h2><p>{step.prompt}</p></div>{revealed?<div className="training-response" role="status"><div className="training-answer-heading"><span className="training-answer-icon" aria-hidden="true">✓</span><span>Réponse de référence · Simulation</span></div><p className="training-answer">{step.answer}</p>{step.detail&&<p className="training-detail">{step.detail}</p>}<div className="training-sources"><h3>Sources officielles</h3><SourceLinks ids={step.sources}/></div></div>:<button className="training-primary" onClick={()=>setRevealed(true)}>Afficher la réponse sourcée</button>}</div>{revealed&&<div className="training-actions"><button className="training-secondary" onClick={()=>{setRevealed(false)}}>Revoir la question</button><button className="training-primary" onClick={next}>{index===selectedCase.steps.length-1?'Terminer l’exercice':'Étape suivante →'}</button></div>}</>}
          </>}
        </section>
      </div>
    </main><footer className="training-footer">MedAI · ENSA Tanger — Ressources consultées le 1er janvier 2027. Les liens ouvrent les publications d’origine ; aucune donnée de patient n’est collectée dans ce mode.</footer>
  </div>
}
