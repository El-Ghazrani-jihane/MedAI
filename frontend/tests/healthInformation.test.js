import {test} from 'node:test'
import assert from 'node:assert/strict'
import {healthTopics,healthSources,matchHealthInfo} from '../src/healthInformation.js'
import {learningMessage,newLearningDialogue} from '../src/learningDialogue.js'

test('all information topics return a sourced direct answer without an assessment',()=>{
  for(const t of healthTopics){
    assert.equal(matchHealthInfo(t.query),t.id)
    const s=learningMessage(newLearningDialogue(),t.query)
    assert.equal(s.caseId,null)
    assert.equal(s.index,null)
    const answer=s.messages.at(-1)
    assert.equal(answer.healthInfo,true)
    assert.deepEqual(answer.sourceIds,t.sources)
    assert.ok(answer.detail)
    assert.ok(t.sources.every(id=>healthSources[id]?.url.startsWith('https://')))
    assert.match(answer.scope,/pas une prescription/)
  }
})
test('medication selection or crisis messages cannot be interpreted as educational information',()=>{
  for(const text of ['Quel médicament prendre ?','Mon enfant a de la fièvre, paracétamol ?', 'J’ai pris trop de paracétamol','Information paracétamol mais il ne respire pas','information ibuprofène ساعدني','Combien de comprimés de paracétamol ?','quel traitement me conseillez vous']){
    assert.equal(matchHealthInfo(text),null,text)
    assert.equal(learningMessage(newLearningDialogue(),text).messages.at(-1).safety,true,text)
  }
})
test('switching from a simulation to a medicine fact sheet stops procedural progression',()=>{
  let s=learningMessage(newLearningDialogue(),'simulation AVC')
  s=learningMessage(s,'À quoi sert le paracétamol ?')
  assert.equal(s.caseId,null)
  assert.equal(s.index,null)
  assert.equal(learningMessage(s,'suivant').messages.at(-1).safety,true)
})
