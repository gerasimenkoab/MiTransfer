chrome.action.onClicked.addListener(async tab=>{
 if(!/^https:\/\/([a-z0-9-]+\.)*i\.mi\.com\//i.test(tab.url||"")){
   await chrome.tabs.create({url:"https://i.mi.com/"}); return;
 }
 await chrome.scripting.executeScript({target:{tabId:tab.id},files:["export.js"]})
})
