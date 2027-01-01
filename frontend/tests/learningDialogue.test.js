import {test} from 'node:test'
import assert from 'node:assert/strict'
import {trainingCases} from '../src/trainingCases.js'
import {matchLearningScenario,newLearningDialogue,learningMessage,selectLearningCase} from '../src/learningDialogue.js'

test('only explicit educational requests can open the learning chat from the home page',()=>{
  assert.equal(matchLearningScenario('Je veux apprendre le massage cardiaque'), 'arret_cardiaque')
  assert.equal(matchLearningScenario('Simulation : étouffement'), 'etouffement')
  assert.equal(matchLearningScenario('Formation hémorragie externe'), 'hemorragie')
  assert.equal(matchLearningScenario('Je veux apprendre les gestes en cas de brûlure'), 'brulure')
  assert.equal(matchLearningScenario('Exercice de perte de connaissance'), 'inconscience')
  assert.equal(matchLearningScenario('Simulation AVC'), 'avc')
  for(const s of ['arrêt cardiaque','Il ne respire pas','Mon père s’étouffe','Comment le sauver ?','Simulation brûlure mais mon ami est blessé','simulation brulure ساعدني','simulation avc 123','simulation: AVC'+' '.repeat(600)+'urgent']){
    assert.equal(matchLearningScenario(s),null,s)
  }
})

test('all six cases produce exact text and sources one step at a time',()=>{
  for(const c of trainingCases){
    let state=selectLearningCase(newLearningDialogue(),c.id)
    assert.equal(state.caseId,c.id)
    assert.equal(state.index,0)
    for(let i=0;i<c.steps.length;i++){
      const last=state.messages.at(-1)
      assert.equal(last.text,c.steps[i].answer)
      assert.deepEqual(last.sourceIds,c.steps[i].sources)
      assert.equal(last.step,i+1)
      state=learningMessage(state,'suivant')
    }
    assert.equal(state.done,true)
    assert.equal(state.messages.at(-1).sourceIds,undefined)
    assert.equal(state.caseId,c.id)
  }
})

test('unexpected real case text pauses the exercise and cannot advance the response',()=>{
  let state=learningMessage(newLearningDialogue(),'simulation arrêt cardiaque')
  state=learningMessage(state,'Il ne respire pas maintenant')
  assert.equal(state.paused,true)
  assert.equal(state.index,0)
  assert.equal(state.messages.at(-1).safety,true)
  assert.equal(state.messages.at(-1).sourceIds,undefined)
  state=learningMessage(state,'suivant')
  assert.equal(state.index,0)
  assert.equal(state.messages.at(-1).safety,true)
  state=learningMessage(state,'simulation AVC')
  assert.equal(state.paused,false)
  assert.equal(state.caseId,'avc')
  assert.equal(state.index,0)
})

test('mixed-script or oversized continuation does not silently become a command',()=>{
  const state=learningMessage(newLearningDialogue(),'formation brûlure')
  const next=learningMessage(state,'suivant ساعدني')
  assert.equal(next.index,0)
  assert.ok(next.paused)
  assert.ok(learningMessage(state,'suivant'+' '.repeat(500)+'urgence').paused)
})

test('repeat is exact and the training flow never fabricates a source',()=>{
  let state=learningMessage(newLearningDialogue(),'apprendre le massage cardiaque')
  const step=state.messages.at(-1)
  state=learningMessage(state,'répéter')
  assert.deepEqual(state.messages.at(-1),step)
  state=learningMessage(state,'donne-moi un médicament')
  assert.ok(state.paused)
  assert.equal(state.messages.at(-1).sourceIds,undefined)
})
