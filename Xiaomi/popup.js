(async () => {
  const language = document.getElementById("lang");
  const info = document.getElementById("info");
  const run = document.getElementById("run");
  const messages = {
    ru: ["Откройте раздел заметок на i.mi.com. Оставьте вкладку открытой до конца выгрузки.",
         "Выгрузить JSON", "Открыть Xiaomi Cloud", "Не удалось запустить выгрузку. Обновите страницу заметок и повторите.", "Не удалось сохранить язык."],
    en: ["Open Notes on i.mi.com. Keep the tab open until the export finishes.",
         "Export JSON", "Open Xiaomi Cloud", "Export could not start. Refresh the Notes tab and try again.", "Could not save your language preference."]
  };
  const [tab] = await chrome.tabs.query({active:true, currentWindow:true});
  const ready = /^https:\/\/([a-z0-9-]+\.)*i\.mi\.com\//i.test(tab?.url || "");
  const settings = await chrome.storage.local.get("lang");
  const saved = settings.lang === "ru" || settings.lang === "en";
  language.value = saved ? settings.lang :
    (/^ru(?:[-_]|$)/i.test(chrome.i18n.getUILanguage()) ? "ru" : "en");
  function display(index = 0) {
    document.documentElement.lang = language.value;
    const labels = messages[language.value];
    info.textContent = labels[index];
    run.textContent = labels[ready ? 1 : 2];
  }
  language.onchange = async () => {
    display();
    language.disabled = run.disabled = true;
    try { await chrome.storage.local.set({lang:language.value}); }
    catch { display(4); }
    finally { language.disabled = run.disabled = false; }
  };
  if (saved) {
    display();
    language.disabled = run.disabled = false;
  } else {
    await language.onchange();
  }
  run.onclick = async () => {
    run.disabled = true;
    try {
      if (ready) {
        await chrome.scripting.executeScript({target:{tabId:tab.id}, files:["export.js"]});
      } else {
        await chrome.tabs.create({url:"https://i.mi.com/"});
      }
      window.close();
    } catch { display(3); run.disabled = false; }
  };
})();
