// Parcours pédagogiques indépendants du registre clinique.
// Paraphrases fixes de ressources publiques, consultées le 01/01/2027.
// Ni ces objets, ni leur progression ne peuvent ouvrir une session de secours.
export const trainingSources = {
  ercBls: { name: 'European Resuscitation Council', title: 'Guidelines 2025 — Adult Basic Life Support', detail: 'p. 3–5, reconnaissance, alerte, RCP et DAE', url: 'https://www.erc.edu/media/wrhj5sye/gl2025-04-bls-e.pdf#page=4' },
  ercChoking: { name: 'European Resuscitation Council', title: 'Guidelines 2025 — First Aid', detail: 'p. 17, obstruction des voies aériennes', url: 'https://www.erc.edu/media/i2vllpae/gl2025-12-faid-e.pdf#page=17' },
  ercRecovery: { name: 'European Resuscitation Council', title: 'Guidelines 2025 — First Aid', detail: 'p. 15–16, position latérale de sécurité', url: 'https://www.erc.edu/media/i2vllpae/gl2025-12-faid-e.pdf#page=15' },
  crChoking: { name: 'Croix-Rouge française', title: 'L’étouffement', detail: 'Gestes de premiers secours — adulte', url: 'https://www.croix-rouge.fr/les-gestes-de-premiers-secours/etouffement' },
  crBleeding: { name: 'British Red Cross', title: 'First aid for someone bleeding heavily', detail: 'Premiers secours, adulte', url: 'https://www.redcross.org.uk/first-aid/learn-first-aid/bleeding-heavily' },
  crBurn: { name: 'British Red Cross', title: 'First aid for burns', detail: 'Brûlures thermiques, adulte', url: 'https://www.redcross.org.uk/first-aid/learn-first-aid/burns?HighVisibilitySwitch=1' },
  nhsBurn: { name: 'NHS', title: 'Burns and scalds', detail: 'Refroidissement, protection, situations graves', url: 'https://www.nhs.uk/conditions/burns-and-scalds/' },
  nhsCooling: { name: 'Queen Victoria Hospital NHS Foundation Trust', title: 'Burns first aid and prevention', detail: 'Refroidissement, maintien de la chaleur corporelle et absence de glace', url: 'https://www.qvh.nhs.uk/our-services/plastic-surgery-and-burns/burns/burns-first-aid-and-prevention/' },
  nhsFirstAid: { name: 'NHS', title: 'First aid', detail: 'Précautions lors du refroidissement des brûlures', url: 'https://www.nhs.uk/tests-and-treatments/first-aid/' },
  crStroke: { name: 'British Red Cross', title: 'Stroke: learn first aid', detail: 'Repérage FAST, appel et réconfort', url: 'https://www.redcross.org.uk/first-aid/learn-first-aid/stroke' },
  asaStroke: { name: 'American Stroke Association', title: 'Stroke, TIA and Warning Signs', detail: 'Alerte immédiate, heure de début des symptômes', url: 'https://www.stroke.org/en/help-and-support/resource-library/lets-talk-about-stroke/stroke-tia-and-warning-signs' },
}

export const trainingCases = [
  {
    id: 'arret_cardiaque', title: 'Arrêt cardiaque', icon: 'heart',
    description: 'Cas fictif : un adulte s’effondre. Il ne répond pas et ne respire pas normalement. Le lieu est sûr. Le témoin n’a pas appris les insufflations.',
    scope: 'Adulte, arrêt présumé sans contexte particulier de noyade ou de traumatisme. Exercice sur mannequin, pas sur une personne.',
    steps: [
      { id: 'alert', title: 'Alerte immédiate', prompt: 'Quelle est la priorité lorsque l’adulte ne répond pas ?', answer: 'Appeler aussitôt les secours en haut-parleur. Évaluer la respiration en attendant la réponse du régulateur.', sources: ['ercBls'] },
      { id: 'compress', title: 'Compressions thoraciques', prompt: 'Dans ce scénario, la respiration est anormale. Quel geste étudie-t-on ?', answer: 'Commencer les compressions au centre du thorax, mains superposées, bras tendus.', detail: 'Rythme : 100 à 120 par minute. Profondeur adulte : 5 à 6 cm. Laisser le thorax se relâcher après chaque compression et limiter les interruptions. Témoin non formé aux insufflations : compressions continues, sous les instructions du régulateur.', sources: ['ercBls'] },
      { id: 'aed', title: 'Défibrillateur', prompt: 'Un autre témoin apporte un DAE. Comment l’utiliser ?', answer: 'Allumer le DAE et respecter ses indications visuelles et sonores dès qu’il est disponible.', detail: 'Ne pas toucher la victime pendant l’analyse ou le choc. Reprendre les compressions aussitôt sur indication de l’appareil.', sources: ['ercBls'] },
      { id: 'relay', title: 'Relais', prompt: 'Quand la réanimation est-elle relayée dans ce cas ?', answer: 'Poursuivre la réanimation sous guidage des secours jusqu’à la prise en charge ou à leurs instructions.', sources: ['ercBls'] },
    ],
  },
  {
    id: 'etouffement', title: 'Étouffement', icon: 'air',
    description: 'Cas fictif : pendant un repas, un adulte conscient ne peut plus parler ni tousser efficacement. Un second témoin appelle les secours.',
    scope: 'Obstruction sévère de l’adulte hors grossesse et situations nécessitant une technique adaptée. La gestuelle se travaille en formation.',
    steps: [
      { id: 'recognize', title: 'Reconnaissance et alerte', prompt: 'Comment distinguer une obstruction sévère ?', answer: 'Une toux inefficace ou l’impossibilité soudaine de parler évoquent une obstruction grave. Faire prévenir les secours.', detail: 'Avec une toux efficace, la conduite est différente : encourager la personne à tousser.', sources: ['ercChoking'] },
      { id: 'back', title: 'Claques dorsales', prompt: 'Dans ce cas, la toux n’est plus efficace. Quelle technique est enseignée en premier ?', answer: 'Pencher la personne en avant et donner jusqu’à cinq claques entre les omoplates.', detail: 'Contrôler après chaque claque si l’obstacle est expulsé ; arrêter les claques si l’obstruction est levée.', sources: ['crChoking'] },
      { id: 'thrust', title: 'Compressions abdominales', prompt: 'Dans la simulation, les claques n’ont pas levé l’obstruction.', answer: 'Effectuer au maximum cinq compressions abdominales, puis alterner les deux techniques si nécessaire.', detail: 'Le poing se place entre le nombril et le bas du sternum, avec traction vers l’intérieur et le haut. Ne jamais répéter après résolution ou perte de connaissance.', sources: ['ercChoking', 'crChoking'] },
      { id: 'change', title: 'Changement d’état', prompt: 'Que faut-il retenir si la personne ne répond plus ?', answer: 'Suivre les secours ; si elle ne répond plus et ne respire pas normalement, débuter la RCP.', detail: 'Ne pas chercher un objet invisible avec les doigts. Une personne ayant reçu des compressions abdominales ou thoraciques doit être examinée par un professionnel.', sources: ['ercChoking', 'ercBls'] },
    ],
  },
  {
    id: 'hemorragie', title: 'Hémorragie externe', icon: 'drop',
    description: 'Cas fictif : une plaie de l’avant-bras d’un adulte saigne abondamment. La personne répond et respire normalement. Aucun objet n’est fiché dans la plaie.',
    scope: 'Plaie externe accessible, sans objet implanté ni autre menace immédiate. Ne couvre pas les amputations ni les hémorragies internes.',
    steps: [
      { id: 'press', title: 'Pression directe', prompt: 'Quel geste aide immédiatement à limiter une perte de sang importante ?', answer: 'Exercer une pression manuelle ferme directement sur la plaie, avec un tissu propre si disponible.', sources: ['crBleeding'] },
      { id: 'alert', title: 'Appel des secours', prompt: 'Que doit faire le second témoin en parallèle ?', answer: 'Faire appeler immédiatement les secours, sans interrompre la compression de la plaie.', sources: ['crBleeding'] },
      { id: 'maintain', title: 'Maintien et surveillance', prompt: 'Que fait le témoin dans l’attente de l’équipe ?', answer: 'Maintenir la pression sur la plaie jusqu’au relais des secours et signaler toute aggravation.', detail: 'Les situations où la pression ne suffit pas nécessitent une conduite adaptée aux instructions du régulateur et à la formation du témoin.', sources: ['crBleeding'] },
    ],
  },
  {
    id: 'brulure', title: 'Brûlure thermique', icon: 'flame',
    description: 'Cas fictif : un adulte s’est brûlé l’avant-bras avec de l’eau chaude. La source de chaleur est écartée, la peau n’est pas en contact avec un produit chimique.',
    scope: 'Brûlure thermique localisée chez un adulte. Ne couvre pas les brûlures électriques, chimiques, des voies respiratoires ou étendues.',
    steps: [
      { id: 'cool', title: 'Refroidissement', prompt: 'Quel est le premier geste enseigné ?', answer: 'Refroidir la zone brûlée sous de l’eau courante fraîche pendant vingt minutes.', detail: 'Ne pas utiliser de glace. Garder le reste du corps au chaud.', sources: ['nhsBurn', 'nhsCooling'] },
      { id: 'protect', title: 'Protection de la peau', prompt: 'Quelle précaution appliquer autour de la brûlure ?', answer: 'Retirer les bijoux ou vêtements proches qui ne collent pas à la peau.', detail: 'Ne pas arracher ce qui adhère. Après refroidissement, poser une protection propre, sans serrer ; ne pas appliquer de crème.', sources: ['nhsBurn', 'nhsFirstAid'] },
      { id: 'evaluation', title: 'Orientation', prompt: 'Dans le cas d’une brûlure importante ou profonde, quelle est la suite ?', answer: 'Faire intervenir les secours sans attendre. En cas d’incertitude, demander rapidement un avis médical.', sources: ['crBurn', 'nhsBurn'] },
    ],
  },
  {
    id: 'inconscience', title: 'Inconscience', icon: 'position',
    description: 'Cas fictif : un adulte ne répond pas, mais respire normalement. Aucun traumatisme n’est rapporté. L’environnement est sûr.',
    scope: 'Perte de réponse non traumatique, respiration normale. La position latérale n’est pas la conduite en cas de respiration anormale ou de traumatisme.',
    steps: [
      { id: 'alert', title: 'Alerte et évaluation', prompt: 'Que doit faire le témoin en premier ?', answer: 'Alerter les secours et vérifier la respiration en suivant les instructions du régulateur.', sources: ['ercBls', 'ercRecovery'] },
      { id: 'position', title: 'Position latérale de sécurité', prompt: 'Dans ce scénario, la respiration est normale et aucun traumatisme n’est présent.', answer: 'Placer la personne de côté, dans une position stable qui permet de maintenir ses voies respiratoires ouvertes.', detail: 'Le schéma de l’ERC décrit le placement des bras, de la jambe et de la tête. L’apprentissage pratique est indispensable.', sources: ['ercRecovery'] },
      { id: 'monitor', title: 'Surveillance', prompt: 'Pourquoi ne faut-il pas laisser la personne sans surveillance ?', answer: 'Contrôler régulièrement la respiration et informer immédiatement les secours de toute modification.', detail: 'Si l’adulte ne répond plus et ne respire pas normalement, la conduite change : RCP sous les instructions des secours.', sources: ['ercRecovery', 'ercBls'] },
    ],
  },
  {
    id: 'avc', title: 'Suspicion d’AVC', icon: 'brain',
    description: 'Cas fictif : un adulte présente soudain une faiblesse du visage et des difficultés à parler. Il est conscient.',
    scope: 'Repérage de signes d’alerte, pas un diagnostic. Même des signes transitoires nécessitent une évaluation urgente.',
    steps: [
      { id: 'alert', title: 'Appel immédiat', prompt: 'Quelle est la priorité face à ces signes soudains ?', answer: 'Appeler les secours sans délai dès la suspicion d’AVC, même si les symptômes disparaissent.', sources: ['crStroke', 'asaStroke'] },
      { id: 'fast', title: 'Repérage FAST', prompt: 'Quelles informations peuvent être transmises sans retarder l’appel ?', answer: 'Observer le sourire, la capacité à lever les deux bras et la clarté de la parole.', detail: 'Un visage asymétrique, un bras faible ou une parole altérée sont des signes d’alerte. Le test ne confirme ni n’exclut seul un AVC.', sources: ['crStroke', 'asaStroke'] },
      { id: 'time', title: 'Transmission', prompt: 'Quelle précision est particulièrement utile aux secours ?', answer: 'Noter l’heure d’apparition des symptômes, si elle est connue, et la communiquer aux secours.', sources: ['asaStroke'] },
      { id: 'wait', title: 'Attente des secours', prompt: 'Que faire pendant l’attente ?', answer: 'Rester auprès de la personne, la rassurer et transmettre les informations au régulateur.', sources: ['crStroke'] },
    ],
  },
]

// Avancement borné au parcours fictif. Aucune donnée de patient ni décision clinique.
export function advanceTraining(caseId, index) {
  const item = trainingCases.find(c => c.id === caseId)
  if (!item || !Number.isInteger(index) || index < 0 || index >= item.steps.length) return null
  return index + 1 === item.steps.length ? null : index + 1
}
