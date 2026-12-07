"use strict";
const assert=require("node:assert/strict");
const {validateWolframDelimiters:validate}=require("../tools/wolfram-delimiters.cjs");
assert.doesNotThrow(()=>validate('f["[", (* outer ] (* inner { *) *) {1,2}]',"valid"));
for(const code of ["([)]","f[{1,2]","f[1","f[\"hi","(* incomplete"])assert.throws(()=>validate(code,"fixture"),/delimiter/);
console.log("Wolfram delimiter scanner: valid nested comment/string and 5 negative fixtures passed.");
