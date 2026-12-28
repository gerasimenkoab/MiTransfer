void (async()=>{
 if(!/^https:\/\/([a-z0-9-]+\.)*i\.mi\.com\//i.test(location.href))return;
 const settings=await chrome.storage.local.get("lang");
 const resolveLanguage=value=>value==="ru"||value==="en" ? value :
   (/^ru(?:[-_]|$)/i.test(chrome.i18n.getUILanguage())?"ru":"en");
 let lang=resolveLanguage(settings.lang);
 const labels={
  stop:["Остановить","Stop"],close:["Закрыть","Close"],
  read:["Читаю список заметок…","Reading the note list…"],
  xiaomi:["Ошибка Xiaomi ","Xiaomi error "],
  format:["Неизвестный формат списка","Unknown note list format"],
  missing:["Нет номера записи","Missing note ID"],
  page:["Не удалось получить следующую страницу","Could not fetch the next page"],
  empty:["Нет доступных записей","No notes available"],
  content:["Нет полного текста","Full text unavailable"],
  blank:["Пустая запись","Empty note"],
  download:["Скачать JSON ещё раз","Download JSON again"],
  error:["Сбой. Откройте раздел заметок на i.mi.com и повторите. ","Open Notes on i.mi.com and try again. "],
  progress:["Обработано {0} из {1}. Ошибок {2}.","Processed {0} of {1}. Errors: {2}."],
  full:["Список обработан. ","Export complete. "],
  partial:["Неполная копия! ","Incomplete backup! "],
  saved:["Сохранено {0} из {1}. Сверьте число с Xiaomi.","Saved {0} of {1}. Compare the count with Xiaomi."]
 };
 const t=(key,...args)=>labels[key][lang==="en"?1:0].replace(/\{(\d+)\}/g,(_,n)=>args[n]);
 if(document.getElementById("mi-export-300"))return;
 const box=document.createElement("div");box.id="mi-export-300";
 box.style.cssText="position:fixed;top:20px;right:20px;background:#123452;color:white;padding:22px;z-index:2147483647;font:16px/1.6 sans-serif;max-width:380px;border-radius:12px";
 document.body.append(box);
 const msg=document.createElement("div"),button=document.createElement("button");
 box.append(msg,button);button.style.cssText="background:white;color:#123452;padding:8px;margin-top:12px;cursor:pointer";
 let finished=false, download, status=()=>t("read");
 function render(){
  box.lang=lang;
  msg.textContent=status();
  button.textContent=t(finished?"close":"stop");
  if(download)download.textContent=t("download");
 }
 function update(changes,area){
  if(area==="local" && changes.lang){
   lang=resolveLanguage(changes.lang.newValue);
   render();
  }
 }
 chrome.storage.onChanged.addListener(update);
 render();
 let stop=false;button.onclick=()=>stop=true;
 const pause=ms=>new Promise(r=>setTimeout(r,ms));
 async function get(path){
  for(let i=0;i<3;i++){
   try{
    const r=await fetch(path,{credentials:"same-origin",mode:"same-origin",cache:"no-store",signal:AbortSignal.timeout(25000)});
    if(!r.ok)throw Error("HTTP "+r.status);
    const s=await r.text();
    const j=JSON.parse(s.replace(/("(?:id|folderId|tag|syncTag)"\s*:\s*)(\d{16,})/g,'$1"$2"'));
    if(!j.data||j.code&&Number(j.code)!==0)throw Error(t("xiaomi")+(j.code??""));
    return j.data;
   }catch(e){if(i===2||stop)throw e;await pause(1500*(i+1))}
  }
 }
 const out={format:"mi-text-1",notes:[],errors:[],expected:0,complete:false};
 try{
  const list=new Map();let tag="",more=false;
  do{
   const d=await get("/note/full/page/?limit=1000&ts="+Date.now()+(tag?"&syncTag="+encodeURIComponent(tag):""));
   if(!Array.isArray(d.entries))throw Error(t("format"));
   const before=list.size;
   for(const e of d.entries){
    if(e.type==="folder"||Number(e.deleteTime)>0||e.status==="deleted")continue;
    if(e.id==null)throw Error(t("missing"));
    list.set(String(e.id),e)
   }
   more=!!(d.hasMore||d.isLastPage===false||d.lastPage===false||d.entries.length===1000&&d.isLastPage==null);
   if(more&&(!d.syncTag||list.size===before||tag===String(d.syncTag)))throw Error(t("page"));
   tag=String(d.syncTag||"");
  }while(more&&!stop);
  out.expected=list.size;
  if(!list.size)throw Error(t("empty"));
  for(const [id,e] of list){
   if(stop)break;
   status=()=>t("progress", out.notes.length+out.errors.length,list.size,out.errors.length);render();
   try{
    const a=(await get("/note/note/"+encodeURIComponent(id)+"/?ts="+Date.now())).entry;
    if(!a||String(a.id)!==id||typeof a.content!=="string")throw Error(t("content"));
    let info=a.extraInfo||e.extraInfo||{};
    if(typeof info==="string")info=JSON.parse(info);
    const title=info.title||a.subject||e.subject||"";
    if(!title&&!a.content.trim())throw Error(t("blank"));
    out.notes.push({id,title,content:a.content,created:a.createDate,modified:a.modifyDate,original:a});
   }catch(err){out.errors.push({id,error:String(err)});if(!out.notes.length&&out.errors.length>=3)break}
   await pause(170)
  }
  out.complete=!stop&&out.notes.length===out.expected;
  status=()=>t(out.complete?"full":"partial")+t("saved",out.notes.length,out.expected);
  if(out.notes.length||out.errors.length){
   const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(out)],{type:"application/json"}));
   a.download="Xiaomi-"+(out.complete?"":"PARTIAL-")+Date.now()+".json";download=a;a.style.color="white";box.append(document.createElement("br"),a);a.click()
  }
 }catch(e){status=()=>t("error")+String(e.message||e).slice(0,100)}
 finished=true;render();
 button.onclick=()=>{
  chrome.storage.onChanged.removeListener(update);
  if(download)URL.revokeObjectURL(download.href);
  box.remove();
 }
})();
