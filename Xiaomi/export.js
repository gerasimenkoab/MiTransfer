(async()=>{
 if(document.getElementById("mi-export-300"))return;
 const box=document.createElement("div");box.id="mi-export-300";
 box.style.cssText="position:fixed;top:20px;right:20px;background:#123452;color:white;padding:22px;z-index:2147483647;font:16px/1.6 sans-serif;max-width:380px;border-radius:12px";
 document.body.append(box);
 const msg=document.createElement("div"),button=document.createElement("button");
 box.append(msg,button);button.textContent="Остановить";button.style.cssText="background:white;color:#123452;padding:8px;margin-top:12px;cursor:pointer";
 let stop=false;button.onclick=()=>stop=true;
 const pause=ms=>new Promise(r=>setTimeout(r,ms));
 async function get(path){
  for(let i=0;i<3;i++){
   try{
    const r=await fetch(path,{credentials:"same-origin",mode:"same-origin",cache:"no-store",signal:AbortSignal.timeout(25000)});
    if(!r.ok)throw Error("HTTP "+r.status);
    const s=await r.text();
    const j=JSON.parse(s.replace(/("(?:id|folderId|tag|syncTag)"\s*:\s*)(\d{16,})/g,'$1"$2"'));
    if(!j.data||j.code&&Number(j.code)!==0)throw Error("Ошибка Xiaomi "+(j.code??""));
    return j.data;
   }catch(e){if(i===2||stop)throw e;await pause(1500*(i+1))}
  }
 }
 const out={format:"mi-text-1",notes:[],errors:[],expected:0,complete:false};
 try{
  msg.textContent="Читаю список заметок…";
  const list=new Map();let tag="",more=false;
  do{
   const d=await get("/note/full/page/?limit=1000&ts="+Date.now()+(tag?"&syncTag="+encodeURIComponent(tag):""));
   if(!Array.isArray(d.entries))throw Error("Неизвестный формат списка");
   const before=list.size;
   for(const e of d.entries){
    if(e.type==="folder"||Number(e.deleteTime)>0||e.status==="deleted")continue;
    if(e.id==null)throw Error("Нет номера записи");
    list.set(String(e.id),e)
   }
   more=!!(d.hasMore||d.isLastPage===false||d.lastPage===false||d.entries.length===1000&&d.isLastPage==null);
   if(more&&(!d.syncTag||list.size===before||tag===String(d.syncTag)))throw Error("Не удалось получить следующую страницу");
   tag=String(d.syncTag||"");
  }while(more&&!stop);
  out.expected=list.size;
  if(!list.size)throw Error("Нет доступных записей");
  for(const [id,e] of list){
   if(stop)break;
   msg.textContent="Обработано "+(out.notes.length+out.errors.length)+" из "+list.size+". Ошибок "+out.errors.length;
   try{
    const a=(await get("/note/note/"+encodeURIComponent(id)+"/?ts="+Date.now())).entry;
    if(!a||String(a.id)!==id||typeof a.content!=="string")throw Error("Нет полного текста");
    let info=a.extraInfo||e.extraInfo||{};
    if(typeof info==="string")info=JSON.parse(info);
    const title=info.title||a.subject||e.subject||"";
    if(!title&&!a.content.trim())throw Error("Пустая запись");
    out.notes.push({id,title,content:a.content,created:a.createDate,modified:a.modifyDate,original:a});
   }catch(err){out.errors.push({id,error:String(err)});if(!out.notes.length&&out.errors.length>=3)break}
   await pause(170)
  }
  out.complete=!stop&&out.notes.length===out.expected;
  msg.textContent=(out.complete?"Список обработан. ":"Неполная копия! ")+"Сохранено "+out.notes.length+" из "+out.expected+". Сверьте число с Xiaomi.";
  if(out.notes.length||out.errors.length){
   const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(out)],{type:"application/json"}));
   a.download="Xiaomi-"+(out.complete?"":"PARTIAL-")+Date.now()+".json";a.textContent="Скачать JSON ещё раз";a.style.color="white";box.append(document.createElement("br"),a);a.click()
  }
 }catch(e){msg.textContent="Сбой. Откройте раздел заметок на i.mi.com и повторите. "+String(e).slice(0,100)}
 button.textContent="Закрыть";button.onclick=()=>box.remove()
})();
