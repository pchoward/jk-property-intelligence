import assert from 'node:assert/strict';
import test from 'node:test';
import {reportedConflicts} from '../src/report-evidence.ts';

test('preserves both applicable years and identifies the municipal card',()=>{
 const state={'Actual year built':{status:'reported',value:1980}};
 const city=[{name:'Waterbury assessor',rows:[{'Actual year built':1972,'Card number':1}]}];
 assert.deepEqual(reportedConflicts(state,city),[
  {field:'Actual year built',name:'Waterbury assessor',card:1,local:1972,state:1980},
 ]);
});

test('excludes unavailable or differently scoped area values and matching years',()=>{
 const state={
  'Actual year built':{status:'reported',value:1980},
  'Reported living area (sq ft)':{status:'missing',value:1500},
 };
 const city=[{name:'Hartford assessor',rows:[
  {'Actual year built':1980,'Gross built area (sq ft)':5000},
  {'Actual year built':null,'Reported living area (sq ft)':1100},
 ]}];
 assert.deepEqual(reportedConflicts(state,city),[]);
});
