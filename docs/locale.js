(() => {
"use strict";
const packs=[];
function register(pack){
 if(packs.some(item=>item.code===pack.code))throw new Error("Duplicate locale: "+pack.code);
 packs.push(pack);
}
register({code:"zh-CN",label:"简体中文",source:0});
register({code:"en",label:"English",source:1});
function read(pair,lang){
 const pack=packs[lang]??packs[0],value=pair[pack.source];
 return pack.transform?pack.transform(value):value;
}
const translate=(section,key,pair,lang)=>packs[lang]?.[section]?.[key]??read(pair,lang);
const title=(id,pair,lang)=>translate("titles",id,pair,lang);
window.atlasLocale={packs,register,read,translate,title};
})();
