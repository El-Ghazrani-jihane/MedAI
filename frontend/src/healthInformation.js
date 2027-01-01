// Fiches d'information générale (adultes). Elles ne sont jamais sélectionnées
// d'après les symptômes d'un patient et ne déclenchent aucune prescription.
export const healthSources = {
  nhsParacetamol: {name:'NHS', title:'Paracetamol for adults', detail:'Indications et précautions',url:'https://www.nhs.uk/medicines/paracetamol-for-adults/'},
  nhsIbuprofen: {name:'NHS',title:'Ibuprofen for adults',detail:'Indications, risques et contre-indications',url:'https://www.nhs.uk/medicines/ibuprofen-for-adults/'},
  whoAntibiotics: {name:'OMS',title:'Antibiotic resistance',detail:'Utilisation appropriée des antibiotiques',url:'https://www.who.int/docs/librariesprovider2/default-document-library/what-you-need-to-know-about-antibiotic-resistance-eng-(1).pdf'},
  nhsFever: {name:'NHS',title:'High temperature (fever) in adults',detail:'Conseils pour l’adulte et recours aux soins',url:'https://www.nhs.uk/symptoms/fever-in-adults/'},
  nhsHeadache: {name:'NHS',title:'Headaches',detail:'Conseils généraux et signes d’alerte',url:'https://www.nhs.uk/symptoms/headaches/'},
}
export const healthTopics = [
  {id:'paracetamol',title:'Paracétamol',query:'À quoi sert le paracétamol ?',aliases:['paracetamol'],
    text:'Le paracétamol est un médicament antalgique et antipyrétique : il est utilisé pour soulager certaines douleurs et réduire la fièvre chez l’adulte. Il ne traite pas toutes leurs causes.',
    detail:'Un surdosage peut être grave, notamment pour le foie. Certains produits contre le rhume contiennent déjà du paracétamol : il faut vérifier leur composition. En cas de doute sur son usage ou si vous prenez déjà des médicaments, demandez conseil à un pharmacien ou un médecin.',
    sources:['nhsParacetamol']},
  {id:'ibuprofene',title:'Ibuprofène',query:'À quoi sert l’ibuprofène ?',aliases:['ibuprofene'],
    text:'L’ibuprofène est un anti-inflammatoire non stéroïdien (AINS). Il peut réduire certaines douleurs, inflammations et la fièvre chez l’adulte.',
    detail:'Ce médicament ne convient pas à tout le monde, notamment en cas de certains antécédents digestifs, de maladies rénales ou de grossesse. Des interactions sont possibles. Un professionnel de santé doit vérifier qu’il est adapté à la personne.',
    sources:['nhsIbuprofen']},
  {id:'antibiotiques',title:'Antibiotiques',query:'À quoi servent les antibiotiques ?',aliases:['antibiotique','antibiotiques'],
    text:'Les antibiotiques servent à traiter des infections bactériennes. Ils ne sont pas efficaces contre les virus responsables du rhume ou de la grippe.',
    detail:'Ils doivent être utilisés sur prescription médicale. Leur utilisation inadaptée favorise la résistance aux antibiotiques. Ne réutilisez pas une ancienne ordonnance pour une nouvelle maladie.',
    sources:['whoAntibiotics']},
  {id:'cephalees',title:'Maux de tête',query:'Conseils généraux : mal de tête',aliases:['mal de tete','maux de tete','cephalees','cephalee'],
    text:'Pour des maux de tête légers et habituels, les conseils généraux incluent une hydratation suffisante, des repas réguliers, la détente et des pauses devant les écrans. Si la douleur persiste, revient souvent ou s’aggrave, consultez un médecin.',
    detail:'Un mal de tête soudain et extrêmement intense, une faiblesse du visage ou du corps, un trouble de la parole, une confusion, ou une forte fièvre avec raideur de nuque nécessitent une aide urgente. Cette fiche ne permet pas de déterminer la cause d’un mal de tête.',
    sources:['nhsHeadache']},
  {id:'fievre',title:'Fièvre chez l’adulte',query:'Conseils généraux : fièvre adulte',aliases:['fievre adulte','fievre chez l adulte','fievre'],
    text:'Pour la fièvre chez un adulte, les conseils généraux sont de se reposer et de boire suffisamment d’eau afin de limiter la déshydratation. La fièvre est un symptôme et ne permet pas d’identifier à elle seule la cause.',
    detail:'Si la fièvre ne s’améliore pas ou s’aggrave malgré les soins habituels, demandez rapidement un avis médical. En cas de signes graves ou de détresse, contactez les secours. Cette information ne s’applique pas aux nourrissons et ne propose ni diagnostic ni traitement individuel.',
    sources:['nhsFever']},

]
const commands = new Map()
function normalize(value){
  const raw=String(value??'').trim()
  if(raw.length>400||!/^[-\p{Script=Latin}\p{M}\s'’:.,?!]+$/u.test(raw))return null
  return raw.toLowerCase().normalize('NFD').replace(/\p{Diacritic}/gu,'').replace(/[^a-z]+/g,' ').trim()
}
for(const topic of healthTopics){
  commands.set(normalize(topic.query),topic.id)
  for(const term of topic.aliases){
    for(const prefix of ['information','informations','information sur','fiche','conseils generaux','a quoi sert','a quoi servent','qu est ce que','qu est ce qu','c est quoi']){
      for(const article of ['','le','la','l','les','un','une']) commands.set([prefix,article,term].filter(Boolean).join(' '),topic.id)
    }
  }
}
export function matchHealthInfo(text){return commands.get(normalize(text))??null}
export function healthInfoMessage(id){
  const topic=healthTopics.find(t=>t.id===id)
  if(!topic)return null
  return {role:'assistant',title:topic.title,text:topic.text,detail:topic.detail,
    scope:'Information générale, pas une prescription ni une évaluation personnelle.',sourceIds:topic.sources,healthInfo:true}
}
