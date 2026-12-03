'use strict';
const {contextBridge,ipcRenderer}=require('electron');
if(process.isMainFrame)contextBridge.exposeInMainWorld('DHDesktop',Object.freeze({
  openSource:id=>ipcRenderer.invoke('dhfl:open-source',id),
  status:()=>ipcRenderer.invoke('dhfl:status'),
  review:(operation,fixture)=>ipcRenderer.invoke('dhfl:review',operation,fixture),
  onChange:listener=>{
    const handler=(_event,message)=>listener(message);
    ipcRenderer.on('dhfl:change',handler);
    return ()=>ipcRenderer.removeListener('dhfl:change',handler);
  }
}));
