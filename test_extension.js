// Run with node --test test_extension.js. No network or browser profile needed.
const test = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const source = name => fs.readFileSync(path.join(__dirname, 'Xiaomi', name), 'utf8');

function fakeTab() {
  const elements = {lang:{}, info:{}, run:{}};
  const page = {locale:'ru-RU',href:'https://i.mi.com/note/'};
  const state = {};
  const listeners = new Set();
  const chrome = {
    i18n:{getUILanguage:()=>page.locale},
    storage:{
      local:{
        get:async()=>({...state}),
        set:async({lang})=>{
          state.lang=lang;
          for(const listener of listeners)listener({lang:{newValue:lang}},'local');
        }
      },
      onChanged:{addListener:fn=>listeners.add(fn),removeListener:fn=>listeners.delete(fn)}
    },
    tabs:{query:async()=>[{id:1,url:page.href}],create:async opts=>{page.opened=opts.url}},
    scripting:{executeScript:async opts=>{page.script=opts.files[0]}}
  };
  const document = {
    documentElement:{},getElementById:name=>elements[name],
    body:{append:box=>{page.box=box}},
    createElement:()=>({
      style:{}, children:[], append(...nodes){this.children.push(...nodes)},
      click(){page.clicked=true},remove(){page.closed=true}
    })
  };
  const ctx=vm.createContext({
    document,chrome,window:{close(){}},location:page,Blob,AbortSignal,
    URL:{createObjectURL:blob=>{page.blob=blob;return 'blob:test'},revokeObjectURL(){}},
    setTimeout:fn=>fn(),
    fetch:async url=>{
      if(page.gate)await page.gate;
      const id=url.split('/')[3];
      const data=url.includes('/full/')?
        {entries:Array.from({length:300},(_,i)=>({id:String(i+1)}))}:
        {entry:{id,content:'Привет '+id}};
      return {ok:true,text:async()=>JSON.stringify({data})};
    }
  });
  return {page,state,elements,listeners,run:name=>vm.runInContext(source(name),ctx)};
}

test('popup switches, persists and limits injection to Xiaomi Cloud',async()=>{
  const {page,elements,run}=fakeTab();
  await run('popup.js');
  assert.equal(elements.run.textContent,'Выгрузить JSON');
  elements.lang.value='en';
  await elements.lang.onchange();
  await run('popup.js');
  assert.equal(elements.run.textContent,'Export JSON');
  await elements.run.onclick();
  assert.equal(page.script,'export.js');
  page.href='https://i.mi.com.example.org/';
  page.script=null;
  await run('popup.js');
  assert.equal(elements.run.textContent,'Open Xiaomi Cloud');
  await elements.run.onclick();
  assert.equal(page.opened,'https://i.mi.com/');
  assert.equal(page.script,null);
});

test('export, language changes and listener cleanup',async()=>{
  const {page,elements,run,listeners}=fakeTab();
  await run('popup.js');
  let resume;
  page.gate=new Promise(resolve=>{resume=resolve});
  run('export.js');
  await new Promise(resolve=>setImmediate(resolve));
  await new Promise(resolve=>setImmediate(resolve));
  const [msg,button]=page.box.children;
  assert.equal(button.textContent,'Остановить');
  elements.lang.value='en';
  await elements.lang.onchange();
  assert.equal(button.textContent,'Stop');
  resume();
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(button.textContent,'Close');
  assert.match(msg.textContent,/Saved 300 of 300/);
  assert.equal(page.clicked,true);
  const data=JSON.parse(await page.blob.text());
  assert.equal(data.complete,true);
  assert.equal(data.notes[299].content,'Привет 300');
  elements.lang.value='ru';
  await elements.lang.onchange();
  assert.match(msg.textContent,/Сохранено 300 из 300/);
  assert.equal(page.box.children.at(-1).textContent,'Скачать JSON ещё раз');
  button.onclick();
  assert.equal(listeners.size,0);
});

test('first popup uses browser UI language and keeps existing choices', async()=>{
  for (const [locale,expected] of [['ru','ru'],['RU-ru','ru'],['ru_BY','ru'],
      ['en-US','en'],['de','en'],['uk-UA','en'],['rue','en'],['','en']]) {
    const {page,state,elements,run}=fakeTab();
    page.locale=locale;
    await run('popup.js');
    assert.equal(elements.lang.value,expected);
    assert.equal(state.lang,expected);
    page.locale=expected==='ru'?'en-US':'ru-RU';
    await run('popup.js');
    assert.equal(elements.lang.value,expected);
    elements.lang.value=expected==='ru'?'en':'ru';
    await elements.lang.onchange();
    page.locale=locale;
    await run('popup.js');
    assert.notEqual(elements.lang.value,expected);
  }
});
