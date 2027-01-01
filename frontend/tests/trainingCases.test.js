import { test } from 'node:test'
import assert from 'node:assert/strict'
import { trainingCases, trainingSources, advanceTraining } from '../src/trainingCases.js'

const scenarios = ['arret_cardiaque','etouffement','hemorragie','brulure','inconscience','avc']

test('six fixed fictional scenarios only, with explicit scope and official source references', () => {
  assert.deepEqual(trainingCases.map(c=>c.id),scenarios)
  for(const c of trainingCases){
    assert.ok(c.description.startsWith('Cas fictif'))
    assert.ok(c.scope.length>10)
    assert.ok(c.steps.length>=3)
    assert.equal(new Set(c.steps.map(s=>s.id)).size,c.steps.length)
    for(const s of c.steps){
      assert.ok(s.prompt && s.answer && s.title)
      assert.ok(s.sources.length)
      for(const id of s.sources){
        const source=trainingSources[id]
        assert.ok(source?.name && source.title && source.detail)
        assert.equal(new URL(source.url).protocol,'https:')
        assert.ok(['www.erc.edu','www.croix-rouge.fr','www.redcross.org.uk','www.nhs.uk','www.qvh.nhs.uk','www.stroke.org'].includes(new URL(source.url).hostname))
      }
    }
  }
})

test('deterministic exercise progression never jumps to another scenario or wraps around',()=>{
  for(const c of trainingCases){
    for(let i=0;i<c.steps.length;i++)assert.equal(advanceTraining(c.id,i),i===c.steps.length-1?null:i+1)
    for(const i of [-1,c.steps.length,NaN,0.5,'0'])assert.equal(advanceTraining(c.id,i),null)
  }
  assert.equal(advanceTraining('inconnu',0),null)
})
