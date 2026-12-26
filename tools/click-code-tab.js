(() => { document.querySelector('#viewtabs .vtab[data-view="code"]').click();
  document.getElementById("result").dataset.state="full";
  return JSON.stringify({state:document.getElementById("result").dataset.state, code:document.getElementById("code").textContent.slice(0,80), len:document.getElementById("code").textContent.length}); })()
