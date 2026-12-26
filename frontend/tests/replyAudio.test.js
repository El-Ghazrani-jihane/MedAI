import assert from 'node:assert/strict'
import test from 'node:test'
import { localVoice, localUtterance } from '../src/replyAudio.js'

const remote={name:'Remote French',lang:'fr-FR',default:true,localService:false}
const french={name:'Local French',lang:'fr-FR',localService:true}
const arabic={name:'Local Arabic',lang:'ar-SA',localService:true,default:true}
const moroccan={name:'Local Moroccan',lang:'ar-MA',localService:true}

test('only explicit local voices of the requested language are selectable',()=>{
  assert.equal(localVoice([remote,arabic],'fr'),null)
  assert.equal(localVoice([remote,french,arabic],'fr'),french)
  assert.equal(localVoice([remote,french],'darija'),null)
  assert.equal(localVoice([arabic,moroccan],'darija'),moroccan)
})
test('utterance rejects distant or wrong-language voices and preserves exact content',()=>{
  globalThis.SpeechSynthesisUtterance=class{constructor(text){this.text=text}}
  assert.equal(localUtterance('Question ?','fr',remote),null)
  assert.equal(localUtterance('Question ?','fr',arabic),null)
  const utterance=localUtterance('Question ?','fr',french)
  assert.equal(utterance.text,'Question ?')
  assert.equal(utterance.voice,french)
  assert.equal(utterance.lang,'fr-FR')
  assert.equal(utterance.rate,.88)
  delete globalThis.SpeechSynthesisUtterance
})
