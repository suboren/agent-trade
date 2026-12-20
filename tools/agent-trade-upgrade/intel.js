/* Agent Trade staged add-on, no network writes, broker calls, or credentials. */
(() => {
  "use strict";
  const $ = (s, root=document) => root.querySelector(s);
  const E = (tag, text, cls) => {
    const el=document.createElement(tag);
    if(text!==undefined && text!==null) el.textContent=String(text);
    if(cls) el.className=cls;
    return el;
  };
  const safeAnchor = url => {
    try { const u=new URL(url); if(!["https:","http:"].includes(u.protocol)||u.username||u.password)return null;return u.href; }
    catch{return null;}
  };
  const panel=E("dialog",null,"at-dialog");
  panel.setAttribute("aria-labelledby","at-title");
  const heading=E("div",null,"at-heading"),title=E("h2","市場情報與資料品質");title.id="at-title";
  const close=E("button","關閉","at-btn");close.type="button";close.onclick=()=>panel.close();
  heading.append(title,close);panel.append(heading);
  const intro=E("p","情報是待查證的網路資料，不會更改行情、策略或模擬帳本。","at-note");panel.append(intro);
  const nav=E("div",null,"at-tabs"),body=E("div",null,"at-body");
  panel.append(nav,body);document.body.append(panel);
  let tab="intel", intel=null, manifest=null, loading=false, active=null;
  let filter="", channel="",onlyFresh=false;
  const setTab = k => {tab=k;render();};
  const a=E("button","市場情報","at-btn"),b=E("button","資料品質","at-btn");a.type=b.type="button";a.onclick=()=>setTab("intel");b.onclick=()=>setTab("quality");nav.append(a,b);
  function note(text,kind="") {return E("div",text,"at-note at-notice "+kind);}
  function timeText(x) { if(!x)return "未回報"; if(/^\d{4}-\d{2}-\d{2}$/.test(x)) return x+"（日期）";const d=new Date(x);return Number.isNaN(d.valueOf())?"未確認時間":d.toLocaleString("zh-TW",{timeZone:"Asia/Taipei",hour12:false})+" 台北時間"; }
  async function getJSON(path) {
    if(location.protocol==="file:")throw Error("請透過本機 HTTP 伺服器開啟預覽。");
    const ctrl=new AbortController(),clock=setTimeout(()=>ctrl.abort(),10000);
    try{
      const r=await fetch(path,{cache:"no-store",signal:ctrl.signal,credentials:"omit"});
      if(!r.ok)throw Error("HTTP "+r.status);
      const raw=await r.text();if(raw.length>3000000)throw Error("檔案過大");
      const d=JSON.parse(raw);if(!d||typeof d!=="object"||Array.isArray(d)||!d.schema_version)throw Error("JSON 格式不符");
      return d;
    }finally{clearTimeout(clock)}
  }
  async function reload(which="both"){
    if(loading)return;loading=true;render();
    const jobs=[];
    if(which==="both"||which==="intel")jobs.push(getJSON("data/intel.json").then(d=>{if(!Array.isArray(d.items)||!Array.isArray(d.sources))throw Error("情報 schema 錯誤");intel=d;}).catch(e=>{intel={error:String(e.message),items:[],sources:[]}}));
    if(which==="both"||which==="quality")jobs.push(getJSON("data/manifest.json").then(d=>{if(!d.datasets||typeof d.datasets!=="object")throw Error("資料品質 schema 錯誤");manifest=d;}).catch(e=>{manifest={error:String(e.message)}}));
    await Promise.all(jobs);loading=false;render();
  }
  function open(which) {active=document.activeElement;tab=which;if(!panel.open)panel.showModal();render();reload();}
  panel.addEventListener("close",()=>{if(active?.isConnected)active.focus()});
  function exportJSON(name,data) {
    const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
    const link=E("a");link.href=u;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);
  }
  function makeTable(headers,rows) {
    const wrap=E("div",null,"at-table-scroll"),table=E("table",null,"at-table"),head=E("thead"),tr=E("tr");
    headers.forEach(v=>tr.append(E("th",v)));head.append(tr);table.append(head);
    const tbody=E("tbody");rows.forEach(row=>{const t=E("tr");row.forEach(v=>t.append(E("td",v)));tbody.append(t)});table.append(tbody);wrap.append(table);return wrap;
  }
  function render(){
    a.classList.toggle("active",tab==="intel");b.classList.toggle("active",tab==="quality");a.setAttribute("aria-pressed",String(tab==="intel"));b.setAttribute("aria-pressed",String(tab==="quality"));
    body.replaceChildren();
    const toolbar=E("div",null,"at-toolbar"),refresh=E("button","重新讀取快照","at-btn");refresh.type="button";refresh.disabled=loading;refresh.onclick=()=>reload(tab);
    toolbar.append(refresh);body.append(toolbar);if(loading)body.append(note("載入中…"));
    if(tab==="quality") {
      if(!manifest)return;
      if(manifest.error){body.append(note("無法取得資料品質："+manifest.error,"at-warn"));return;}
      body.append(note("預覽版：尚未批准發佈。原始資料仍保留，未宣稱已驗證所有來源。","at-warn"));
      body.append(E("p","來源 Git blob："+String(manifest.source_blob||"—"),"at-note"));
      const names={ohlcv:"日 K",f:"三大法人",m:"融資融券",rv:"月營收",eps:"單季 EPS"};
      body.append(makeTable(["資料","標的","有效筆數","各最新期別／標的數","重複","衝突"],Object.entries(manifest.datasets).map(([k,d])=>[names[k]||k,d.symbols??"—",d.unique_rows??"—",Object.entries(d.latest_period_counts||{}).map(([period,n])=>period+" × "+n).join("、"),d.duplicates||0,d.conflicts||0])));
      body.append(note("資料衝突 "+(manifest.conflict_count??"—")+" 筆；必須回原提供者核對，不能把最後一筆直接當成已驗證正確。","at-warn"));
      const download=E("a","下載衝突清單","at-btn");download.href="data/conflicts.json";download.download="agent-trade-conflicts.json";body.append(download);
      return;
    }
    if(!intel)return;
    if(intel.error){body.append(note("情報快照無法讀取："+intel.error,"at-warn"));return;}
    const status={not_collected:"尚未執行擷取",failed:"全部失敗",partial:"部分來源失敗",complete:"擷取完成"}[intel.state]||"狀態未知";
    body.append(note(status+" · 快照產生時間："+timeText(intel.generated_at)+(intel.state!=="complete"?" · 不視為完整結果":""),intel.state==="complete"?"":"at-warn"));
    const exp=E("button","匯出情報 JSON","at-btn");exp.disabled=!intel.items.length;exp.onclick=()=>exportJSON("agent-trade-intelligence.json",intel);toolbar.append(exp);
    const details=E("details"),summary=E("summary","各來源狀態（"+intel.sources.length+"）");details.append(summary,makeTable(["關鍵字","來源","狀態","項目","檢查時間"],intel.sources.map(s=>[s.query,s.channel,s.status==="ok"?"成功":(s.cached?"失敗／僅舊快取":"失敗："+(s.error_code||"未知")),s.result_count??0,timeText(s.checked_at)])));body.append(details);
    const filters=E("div",null,"at-filters"),q=E("input");q.type="search";q.placeholder="依標題、內文、關鍵字搜尋";q.setAttribute("aria-label","搜尋情報");q.value=filter;
    const select=E("select");select.setAttribute("aria-label","來源篩選");for(const [v,t] of [["","所有來源"],["web","Web"],["github","GitHub"],["youtube","YouTube"],["bilibili","Bilibili"]]){const op=E("option",t);op.value=v;select.append(op)}select.value=channel;
    const label=E("label","只看本次成功來源"),cb=E("input");cb.type="checkbox";cb.checked=onlyFresh;label.prepend(cb);filters.append(q,select,label);body.append(filters);
    const result=E("div",null,"at-results");body.append(result);
    function list(){
      result.replaceChildren();
      const rows=intel.items.filter(i=>{const ev=Array.isArray(i.evidence)?i.evidence:[];const matched=ev.filter(e=>!channel||e.channel===channel);const hay=[i.title,i.snippet,...ev.map(e=>e.query)].join(" ").toLowerCase();return (!channel||matched.length)&&(!onlyFresh||matched.some(e=>!e.stale))&&hay.includes(filter.trim().toLowerCase());});
      result.append(E("p",rows.length+" 筆結果 · 來源內容一律待查證","at-note"));
      if(!rows.length){result.append(note("沒有符合的資料。若尚未擷取，請在電腦執行 collect_intel.py。"));return;}
      rows.slice(0,200).forEach(i=>{
        const card=E("article",null,"at-item"),h=E("h3"),href=safeAnchor(i.url),name=String(i.title||"未命名來源");
        if(href){const link=E("a",name);link.href=href;link.target="_blank";link.rel="noopener noreferrer";h.append(link)}else h.textContent=name;
        const ev=Array.isArray(i.evidence)?i.evidence:[],channels=[...new Set(ev.map(e=>e.channel))].join(" / ");
        const stale=!ev.some(e=>!e.stale);
        card.append(h,E("p",(channels||"未知來源")+" · "+(stale?"舊快取":"本次取得")+" · 待查證","at-label"),E("p","發布："+timeText(i.published_at)+"｜擷取："+timeText(i.retrieved_at),"at-note"));
        if(i.snippet)card.append(E("p",i.snippet,"at-snippet"));result.append(card);
      });
    }
    q.oninput=()=>{filter=q.value;list()};select.onchange=()=>{channel=select.value;list()};cb.onchange=()=>{onlyFresh=cb.checked;list()};list();
  }
  function mount(parent,label,kind) {
    if(!parent)return;const row=E("div",null,"at-entry"),button=E("button",label,"at-btn at-primary");
    button.type="button";button.onclick=()=>open(kind);row.append(button);parent.append(row);
  }
  mount(document.querySelector('.s[data-p="news"]'),"Agent Reach 市場情報","intel");
  mount(document.querySelector('.s[data-p="home"]'),"資料品質 / 快照版本","quality");
  const sim=document.querySelector('.s[data-p="sim"]');
  if(sim){const row=E("div",null,"at-entry"),exp=E("button","備份模擬交易帳本（本機）","at-btn");exp.type="button";
    exp.onclick=()=>{try{const raw=localStorage.getItem("simAcct");if(!raw)throw Error("本機尚無已保存帳本");const data=JSON.parse(raw);if(!Array.isArray(data.tr))throw Error("帳本格式不符");exportJSON("agent-trade-paper-ledger-backup.json",data);status.textContent="已建立本機備份下載。"}catch(e){status.textContent="無法備份："+e.message}};
    const status=E("p","","at-note");row.append(exp,status);sim.append(row);
    window.AgentTradeStorageError=()=>{status.textContent="本機保存失敗：勿關閉頁面，先保留畫面及目前可讀取的帳本備份；備份可能不含尚未寫入的交易。"};
  }
})();
