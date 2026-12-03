import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
const screens=JSON.parse(readFileSync(new URL('../src/screens.json',import.meta.url),'utf8'));
test('all forty unique registered screen routes',()=>{assert.equal(screens.length,40);assert.deepEqual(screens.map(x=>x.id),Array.from({length:40},(_,i)=>'S'+String(i+1).padStart(2,'0')));assert.equal(new Set(screens.map(x=>x.module)).size,9);assert.equal(screens.find(x=>x.id==='S06').title,'Sales Intelligence')});
