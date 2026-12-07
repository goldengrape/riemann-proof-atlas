"use strict";
// Scan delimiters without interpreting strings or nested Wolfram comments.
function validateWolframDelimiters(code,label){
 const close={")":"(","]":"[","}":"{"}, stack=[];
 let string=false, comment=0;
 for(let i=0;i<code.length;i++){
  const c=code[i], next=code[i+1];
  if(string){if(c==="\\")i++;else if(c==='"')string=false;continue;}
  if(c==="("&&next==="*"){comment++;i++;continue;}
  if(comment){if(c==="*"&&next===")"){comment--;i++;}continue;}
  if(c==='"'){string=true;continue;}
  if("([{".includes(c))stack.push(c);
  if(close[c]&&stack.pop()!==close[c])throw Error("Mismatched delimiter in "+label+" at "+i);
 }
 if(string||comment||stack.length)throw Error("Unterminated delimiter, string, or comment in "+label);
}
module.exports={validateWolframDelimiters};
