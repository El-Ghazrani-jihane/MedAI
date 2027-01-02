import test from 'node:test'
import assert from 'node:assert/strict'
import { hasCoordinates, gpsError, locateDevice, mapUrl, landmarkSearchUrl } from '../src/location.js'

test('coordinate validation accepts zero, rejects missing or invalid values', () => {
  assert.equal(hasCoordinates({latitude:0,longitude:0}),true)
  for (const position of [null,{}, {latitude:91,longitude:0}, {latitude:0,longitude:181}, {latitude:NaN,longitude:0}, {latitude:'0',longitude:1}]) assert.equal(hasCoordinates(position),false)
})

test('geolocation distinguishes unsupported browser, insecure context and denial', () => {
  for (const [secure,geolocation,expected] of [[false,null,'insecure'],[true,null,'unsupported'],[true,{getCurrentPosition:(_ok,fail)=>fail({code:1})},'permission']]) {
    const statuses=[]
    locateDevice({secure,geolocation,onStatus:s=>statuses.push(s),onPosition:()=>assert.fail('unexpected location')})
    assert.equal(statuses.at(-1),expected)
  }
  assert.equal(gpsError(2),'unavailable'); assert.equal(gpsError(3),'timeout')
})

test('device coordinates are retrieved with relaxed settings and only one success', () => {
  const results=[]; const calls=[]
  locateDevice({secure:true,geolocation:{getCurrentPosition:(ok,_bad,options)=>{calls.push(options);ok({coords:{latitude:35,longitude:-5,accuracy:25}})}},onStatus:()=>{},onPosition:p=>results.push(p)})
  assert.deepEqual(results,[{latitude:35,longitude:-5,accuracy:25}]);assert.equal(calls[0].enableHighAccuracy,false);assert.equal(calls[0].maximumAge,0)
})

test('unavailable or timed-out location retries once, then returns the final error', () => {
  const statuses=[], attempts=[]
  locateDevice({secure:true,geolocation:{getCurrentPosition:(_ok,fail,options)=>{attempts.push(options);fail({code:3})}},onStatus:s=>statuses.push(s),onPosition:()=>assert.fail('no location')})
  assert.deepEqual(statuses,['waiting','retrying','timeout']);assert.deepEqual(attempts.map(o=>o.enableHighAccuracy),[false,true])
})

test('cancel suppresses late callbacks from a previous session', () => {
  let success, failure;const statuses=[],results=[]
  const cancel=locateDevice({secure:true,geolocation:{getCurrentPosition:(ok,fail)=>{success=ok;failure=fail}},onStatus:s=>statuses.push(s),onPosition:p=>results.push(p)})
  cancel();success({coords:{latitude:35,longitude:-5,accuracy:10}});failure({code:2});assert.deepEqual(statuses,['waiting']);assert.deepEqual(results,[])
})

test('map links include a device marker only when valid coordinates exist', () => {
  const broad=new URL(mapUrl(null));assert.equal(broad.hostname,'www.openstreetmap.org');assert.equal(broad.searchParams.has('marker'),false)
  const p=new URL(mapUrl({latitude:35.12345,longitude:-5.54321,accuracy_m:40}));assert.equal(p.searchParams.get('marker'),'35.12345,-5.54321');assert.ok(p.searchParams.get('bbox'))
  assert.equal(new URL(mapUrl({latitude:91,longitude:0})).searchParams.has('marker'),false)
})

test('manual landmark is encoded but not interpreted as GPS position', () => {
  assert.equal(landmarkSearchUrl('  '),null)
  const link=new URL(landmarkSearchUrl('  Rue & avenue ?  '));assert.equal(link.origin,'https://www.openstreetmap.org');assert.equal(link.searchParams.get('query'),'Rue & avenue ?');assert.equal(link.searchParams.size,1)
})
