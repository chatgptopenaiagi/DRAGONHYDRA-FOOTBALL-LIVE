"use strict";
fetch(new URL("release.json",document.baseURI)).then(r=>{if(!r.ok)throw Error();return r.json()}).then(release=>{
 document.getElementById("release").textContent=release.version;
 const matrix=document.getElementById("matrix");matrix.replaceChildren();
 for(const [platform,items] of Object.entries(release.downloads)){
   const row=document.createElement("div"),label=document.createElement("strong"),links=document.createElement("section");
   label.textContent=platform;row.append(label,links);
   for(const item of items){const a=document.createElement("a");a.href=item.url;a.textContent=item.label;links.append(a)}
   matrix.append(row);
 }
}).catch(()=>{});
