const {test}=require("node:test");
const assert=require("node:assert/strict");
const {apply,initial}=require("../src/dragonhydra_football_live/web/runtime.js");
const snap={schema_version:1,kind:"snapshot",platform:"android",installation:"apk",revision:8,health:"READY",mode:"LOCAL_CACHE",components:{sqlite:{status:"READY",reason_code:"LOCAL"}}};
test("empty, malformed and incompatible envelopes leave initial state safe",()=>{
 for(const x of [null,{},[],{...snap,schema_version:0},{...snap,schema_version:2},{...snap,components:null},{...snap,health:"fake"}])assert.equal(apply(initial(),x),null);
 assert.equal(initial().health,"STARTING");
});
test("full and partial records and offline transition",()=>{
 const first=apply(initial(),snap);assert.equal(first.components.sqlite.status,"READY");assert.deepEqual(apply(initial(),{...snap,components:{php:null}}).components,{});
 const delta={...snap,kind:"delta",from:8,revision:9,mode:"LOCAL_OFFLINE",health:"OFFLINE",fallback:true,components:{network:{status:"OFFLINE"}}};
 assert.equal(apply(first,delta).components.sqlite.status,"READY");assert.equal(apply(first,delta).fallback,true);assert.equal(apply(first,{...delta,from:7}),null);
});
