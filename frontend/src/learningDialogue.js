// Dialogue d'apprentissage local : commandes pédagogiques explicites uniquement.
// Ne jamais utiliser ce module pour interpréter une urgence ou sélectionner une fiche clinique.
import { trainingCases, advanceTraining } from './trainingCases.js'
import {matchHealthInfo,healthInfoMessage} from './healthInformation.js'

function normalize(text) {
  const value=String(text??'').trim()
  if(value.length>500||!/^[-\p{Script=Latin}\p{M}\s'’:.,?!]+$/u.test(value))return null
  return value.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu, '')
    .replace(/[^a-z0-9]+/g,' ').trim().replace(/\s+/g,' ')
}

const aliases = {
  arret_cardiaque:['arret cardiaque','massage cardiaque','rcp','reanimation cardiopulmonaire'],
  etouffement:['etouffement','obstruction des voies aeriennes','heimlich'],
  hemorragie:['hemorragie','hemorragie externe','saignement abondant'],
  brulure:['brulure','brulure thermique'],
  inconscience:['inconscience','perte de connaissance','position laterale de securite','pls'],
  avc:['avc','suspicion d avc','accident vasculaire cerebral'],
}
const explicit = [
  'je veux apprendre','je voudrais apprendre','je souhaite apprendre','apprendre',
  'formation','simulation','exercice','m entrainer','je veux m entrainer',
]
const commands = new Map()
for (const [id, terms] of Object.entries(aliases)) {
  for (const term of terms) {
    for (const prefix of explicit) {
      for(const middle of ['', 'l', 'le', 'la', 'un', 'une', 'd', 'de','sur','sur l','sur le','sur la',
        'les gestes en cas de','les gestes en cas d','les gestes en cas d un','les gestes en cas d une',
        'les gestes pour','les gestes pour un','les gestes pour une','les gestes de premiers secours en cas d',
        'les gestes de premiers secours en cas de']) {
        commands.set([prefix,middle,term].filter(Boolean).join(' '),id)
      }
    }
    commands.set('comment faire '+term+' en simulation',id)
    commands.set('comment faire un '+term+' en simulation',id)
  }
}

export function matchLearningScenario(text) {
  return commands.get(normalize(text)) ?? null
}

export function newLearningDialogue() {
  return { caseId:null, index:null, paused:false, done:false, messages:[
    { role:'assistant', text:'Bienvenue dans l’espace Information santé et apprentissage. Demandez à quoi sert un médicament (par exemple « À quoi sert le paracétamol ? »), des conseils généraux, ou choisissez une simulation de premiers secours. Les réponses sont documentées et ne remplacent pas un professionnel de santé.' },
  ] }
}

function stepMessage(item,index){
  const step=item.steps[index]
  return {role:'assistant',text:step.answer,title:step.title,detail:step.detail??null,sourceIds:step.sources,
    caseId:item.id,step:index+1,total:item.steps.length}
}

function startCase(state,caseId,label){
  const item=trainingCases.find(c=>c.id===caseId)
  if(!item) return state
  return {...state,caseId,index:0,paused:false,done:false,messages:[
    ...state.messages,{role:'user',text:label},
    {role:'assistant',text:item.description,title:'Situation fictive · '+item.title,scope:item.scope},
    stepMessage(item,0),
  ]}
}

export function selectLearningCase(state,caseId){
  const item=trainingCases.find(c=>c.id===caseId)
  return item ? startCase(state,caseId,'Simulation : '+item.title) : state
}

export function learningMessage(state,rawText) {
  const raw=String(rawText??'').trim()
  const value=raw.slice(0,500)
  if(!value) return state
  const healthId=matchHealthInfo(raw)
  if(healthId) return {...state,caseId:null,index:null,paused:false,done:false,messages:[
    ...state.messages,{role:'user',text:value},healthInfoMessage(healthId)]}
  const exact=matchLearningScenario(raw)
  if(exact) return startCase(state,exact,value)
  const cmd=normalize(raw)
  const messages=[...state.messages,{role:'user',text:value}]
  const item=trainingCases.find(c=>c.id===state.caseId)
  const canContinue=item&&state.index!==null&&!state.paused&&!state.done
  if(canContinue&&['suivant','etape suivante','continuer','continue','suite'].includes(cmd)){
    const next=advanceTraining(item.id,state.index)
    if(next===null) return {...state,done:true,messages:[...messages,
      {role:'assistant',text:'Exercice terminé. Vous avez consulté les étapes de ce cas fictif. Cela ne constitue ni un bilan médical ni une certification. Vous pouvez choisir un autre exercice.'}]}
    return {...state,index:next,messages:[...messages,stepMessage(item,next)]}
  }
  if(canContinue&&['repeter','repetition','revoir','repete'].includes(cmd)){
    return {...state,messages:[...messages,stepMessage(item,state.index)]}
  }
  if(['merci','merci beaucoup'].includes(cmd)){
    return {...state,messages:[...messages,{role:'assistant',text:'Avec plaisir. Choisissez un autre exercice ou écrivez « suivant » si un parcours est en cours.'}]}
  }
  // Aucun texte libre ne devient une observation d'un patient, une classe
  // médicale ou une transition. En cas de message imprévu, suspendre l'exercice.
  return {...state,paused:true,messages:[...messages,{role:'assistant',text:'Je ne peux pas évaluer une situation personnelle dans cet espace d’information générale. Si vous décrivez une urgence réelle, appelez les secours maintenant. Pour des symptômes ou un médicament adapté à votre situation, demandez conseil à un professionnel de santé. Vous pouvez choisir une nouvelle fiche ou un scénario fictif.',safety:true}]}
}
