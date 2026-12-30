const test=require('node:test');
const assert=require('node:assert');
const {countFirstAnswers}=require('./first_answers.js');

test('first answers and extra-pass builds are counted apart',()=>{
  const rows=[
    {id:'first-only',result:'passed',extra:[]},
    {id:'first-plus-two-extra',result:'passed',extra:['one more pass before review','asked once more to choose']},
    {id:'extra-only-no-first-answer',result:'failed',extra:['one more pass before review','asked once more to choose']}
  ];
  const c=countFirstAnswers(rows);
  assert.deepStrictEqual(c,{firstAnswers:1,extraPass:1});
});

test('a passed build with no extra pass is a first answer, and only that', ()=>{
  const rows=[
    {id:'pass-a',result:'passed',extra:[]},
    {id:'pass-b',result:'passed',extra:[]}
  ];
  assert.deepStrictEqual(countFirstAnswers(rows),{firstAnswers:2,extraPass:0});
});

test('a build that did not pass is in neither count, with or without an extra pass', ()=>{
  const rows=[
    {id:'failed-no-extra',result:'failed',extra:[]},
    {id:'failed-with-extra',result:'failed',extra:['one more pass before review']},
    {id:'pending-no-extra',result:'pending',extra:[]}
  ];
  assert.deepStrictEqual(countFirstAnswers(rows),{firstAnswers:0,extraPass:0});
});
