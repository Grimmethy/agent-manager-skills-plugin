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
