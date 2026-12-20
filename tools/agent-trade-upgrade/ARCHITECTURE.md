# Agent Trade × Agent Reach｜VNext 架構優化與開發規格

審查日：2026-12-20（台北時間）  
原站：https://suboren.github.io/agent-trade/  
原 repo：https://github.com/suboren/agent-trade  
情報引擎：https://github.com/Panniantong/Agent-Reach

**狀態：獨立審查與開發稿，禁止直接更新原 GitHub、Pages、原帳本、正式資料。** VNext 為本次暫定名稱。

## 1. 原系統審查

這是台股盤後總覽及全球資產研究工具，與微台指期 Replay 專案不同。優點是免建置、可直接開啟的單一 HTML、已具備完整研究功能與本地偏好。應保留原功能，拆分資料/演算法/情報/介面及模擬帳本，而非把所有新功能繼續塞進 index.html。

本次讀取公開 main 的 README.md 與 index.html，根目錄只有這兩個檔案；README 所提資料更新腳本 tools/top120.py 等不在此次取得的 repo 根目錄中，無法確認有完整的資料更新 CI。

- index.html Git blob SHA：1d33742a5875f57d41ed2b1a94daa4d7655296ca；本地 git hash-object 完全一致。
- README blob：3f10fd1f07aa2f70878abc83d1a442760d790f4f。
- 原 HTML：1,602,653 bytes、5,053 實際文字行、16 個 script 區塊、36 處 innerHTML 賦值；沒有 fetch() 呼叫。行情/新聞/多類資料以快照內嵌，不是即時行情。
- 原碼另含 Claude host user/db 條件式同步；在一般 GitHub Pages 不一定可用，不可宣稱已有通用雲端後端。
- 已核對 Agent Reach docs/install.md、runtime/result.py、runtime/cli.py、channels/web.py、github.py、youtube.py、bilibili.py、base.py。搜尋 action 頂層為 items，管理命令則 result；不得混用。

未登入原站、未做任何模擬或真實交易，未安裝 Agent Reach、未部署或更新 repository。

## 2. 原功能基線（不得刪除）

| 原功能區 | 資料/入口 | 新版要求 |
|---|---|---|
| 盤後總覽 | home、D | 日報、指數、廣度、法人及來源 |
| 全球市場 | mkt、GM | 台美股、ETF、加密、FRED、匯率各自 as-of |
| 個股 | stk、STK/STK2/TOP50 | 上市櫃搜尋、K線、財務、籌碼、產業、權值排行 |
| 產業/熱力圖 | IND、OTCIND、HEAT | 成交值/成交量切換；交易活動不可稱淨流入 |
| 個股對比 | cmpv | 2–4 檔、報酬/估值/財務/籌碼/風險/技術，日期與空值一致 |
| 月營收 | rv、SER.rv | 月增/年增/累計、排行、自選、產業篩選 |
| 籌碼 | flow、SER.f/m | 三大法人、融資融券及單位 |
| 主力 | mj、F86 | 外資近1/5日排行，不冒稱券商分點 |
| 基金 | fund、FUND | SEC 13F 持股、期末/申報日期、資料範圍 |
| 資訊 | news、NEWS | 新聞分類、來源、原文、發布時間 |
| 圖表 | chart、HIST | D/W/M、平移/縮放/十字線、MA/BOLL/VOL/MACD/KDJ/RSI |
| 模擬交易 | sim、simAcct | 純紙上演練、多資產、持倉、費用/FX、帳本、匯出/備份 |
| 偏好 | chartfav/chartcfg/rvfav/rvcfg/cmpSel | 保留原資料、版本化及遷移預覽 |

## 3. 實際原始資料審查

從 H()/S() 的字面量解析，不執行原始 JS、不用 eval。以數字等值去重（352 和 352.0 相同）。

| 資料 | 標的數 | 原始列數 | 去重後筆數 | 重複 | 數值衝突 | 最新期間 |
|---|---:|---:|---:|---:|---:|---|
| HIST 日K | 123 | 25,606 | 25,482 | 124 | 0 | 全部 2026-12-18 |
| SER.f 三大法人 | 123 | 4,251 | 3,831 | 420 | 1 | 全部 2026-12-18 |
| SER.m 融資融券 | 123 | 2,979 | 2,979 | 0 | 0 | 全部 2026-12-17 |
| SER.rv 月營收 | 123 | 3,884 | 2,829 | 1,055 | 0 | 全部 2026-11 |
| SER.eps 單季 EPS | 60 | 374 | 368 | 6 | 0 | 52 檔 Q3、8 檔 Q2 |

唯一數值衝突：2330，2026-11-12 的 SER.f，投信欄出現 108 與 120（依 README 為張）；原 S() 後寫入直接覆蓋先前值。不能判定何者正確；必須回原始供應者核對。預覽保留 legacy last-write 語意以便對照，並標記 review_required、publish_approved=false。
OHLCV 的 low≤open/close≤high、正價格、有限值及非負成交量未發現錯誤；這不代表每個交易日完整或行情正確。EPS 缺 63 檔不補零。原 README 說熱力圖 1,101 檔，以上表格僅 H/S 序列，不能把 123 視為全部市場。

## 4. 問題清單與優先順序

P0 是資料/帳本與計算正確性；P1 是架構、功能與安全；P2 是維護治理。行號依本次固定 blob。

| ID | 級別 | 原碼證據 | 問題與驗收修正 |
|---|---|---|---|
| 01 | P0 | 4683–4687、4855–4856 | book() 從起始資金重播交易，但超過 1500 筆 slice(-1500)。可能失去現金及持倉成本依據。改 append-only、輸出完整帳本，暫時達門檻停止新增而非丟棄。測 1501+ 筆。 |
| 02 | P0 | 4663、4692–4700 | at() 沒有 <=d 的值時回傳首筆，可能使用未來的價/FX/基準。只採 available_at≤decision_time；缺價則不可估值，不能 null×價格當0。 |
| 03 | P0 | 4670–4682、4842–4855 | 用最近快照在當日模擬成交，實際 quote date 與 order time、FX 日期不同；FX 一律取最後牌告。保存實際日期/可得時間/來源/快照；依交易日曆檢查，缺或過期則拒絕新單或明確歷史演練。 |
| 04 | P0 | 4711–4716、4725–4732 | 本機儲存失敗被吞掉；宿主雲端以最後 timestamp 判整個帳本，可能覆蓋跨裝置不同事件。改事件 ID/idempotency/revision/衝突處理、備份及明確儲存錯誤。 |
| 05 | P0 | 612–613、4166、4168 | 短日期硬編 2026，跨年錯位；不同資料直接覆蓋。完整 ISO 日期、來源、修訂、同值去重/不同值隔離。 |
| 06 | P0 | 4302、4423 | TOP50 註解市值仍用 11/11 收盤，行情已 12/18。市值須同日有效股數×收盤；日期分開標示，排名重算。 |
| 07 | P1 | 370–377、4176–4188 | 兩套技術指標計算，初始化及暖機期不同。共用 indicators 純函式，公式/設定/測試一致。 |
| 08 | P1 | 單檔 1.6MB、16 scripts | 初始載入全部歷史，global 資料與 UI 耦合。模組化、逐股分片/按需載入、測效能，逐步替換。 |
| 09 | P1 | 354–360、4963–4981、cmpSel | 自選分散，跨模組不同步。統一版本化 watchlists，先備份、顯示合併差異。 |
| 10 | P1 | 333、README | NEWS 手工快照，無可維護情報擷取管線。Agent Reach 唯讀 collector、來源/時效/查證。 |
| 11 | P1 | 4869、4914–4923 | 13F 為舊申報快照，部分先前股數以彙整/媒體推定。保留 accession、申報/報告日、推定警示；不可等同機構即時持倉。 |
| 12 | P1 | 36 處 innerHTML | 導入外部內容後可能產生 XSS。新模組 textContent、HTTP(S) URL 限制、禁止 raw HTML，後續 CSP。 |
| 13 | P2 | README/root | 沒有看到更新工具與 CI。正式 provider、測試、manifest、核准/回退進版控。 |

風險為靜態原碼推導，不代表漏洞已發生或市場數據經驗證。

## 5. 目標架構

```mermaid
flowchart TB
 A[正式市場資料提供者] --> B[Market Data Adapters]
 B --> RAW[原始快照 / SHA / 來源 / 時點]
 RAW --> V[驗證 / Calendar / Corporate Actions]
 V --> Q[衝突隔離與人工核對]
 V --> C[Approved normalized snapshot]
 R[Agent Reach 公開渠道] --> I[Intelligence Collector]
 I --> Z[限額 / 去重 / 快取 / Source Health]
 Z --> E[Evidence Store]
 C --> S[靜態資料分片或 Research API]
 E --> S
 S --> U[研究工作台]
 C --> L[Paper Ledger / Point-in-time Engine]
 L --> U
 U -. 使用者明確操作 .-> L
 E -. 僅供人工研究 .-> U
```

**不連券商、不真實下單。** Agent Reach 不可以社群內容直接產生交易命令或更改正式行情。

### 5.1 部署策略

1. 首階段維持 GitHub Pages 靜態前端。CLI 由本機/使用者核准的 CI 隔離 worker 執行後生成公開 JSON；GitHub Pages 本身不能執行 Python 或保存私人金鑰。不需為此一開始就上重後端。
2. 正式市場資料由符合授權、限流和使用規範的結構化提供者引入。TWSE/TPEx/TAIFEX/MOPS/SEC/FRED 來自原 README 的來源清單，串接前需核對最新官方介面和更新條件。Agent Reach 負責情報而非行情真值。
3. 原始資料不可變、正規化資料分片、source manifest、approved release 指標。更新先 staging，若失敗保留上一核准版；完整驗證及人工批准後才原子切換 latest.json。
4. SQLite/PostgreSQL 與 /api/v1 只在資料量、登入、跨裝置或按需搜尋需求增加時引入；需認證、TLS、CORS allowlist、限流及觀測。
5. 自選與紙上帳本維持私有，不可放入 Git/public JSON。預設本機 IndexedDB，若啟用雲端需另外批准及 revision merge。
6. 不直接覆蓋 main，不發布 GitHub Pages、不 push；輸出本地 preview、diff、測試與 rollback。

### 5.2 建議目錄（目標，未全實作）

```text
agent-trade/
  web/
    index.html
    src/
      app/router, state, preferences
      components/
      features/ overview, market, stock, revenue, industry, flow,
                ranking, fund, news, chart, compare, paper, intelligence
      core/ instruments, indicators, calendar, data-client, formats
      styles/tokens.css
  pipeline/
    adapters/ twse, tpex, taifex, mops, sec, fred
    intelligence/agent_reach_adapter.py
    normalize/ validate/ reconcile/ manifest/ jobs/
  domain/
    paper/ledger.py pricing.py costs.py valuation.py
    research/ratios.py returns.py technical.py
  data/
    schema/
    releases/<id>/manifest.json
    releases/<id>/market/
    releases/<id>/series/<symbol>.json
    releases/<id>/intelligence.json
    latest.json
  tests/unit, contract, integration, golden, e2e
  docs/architecture.md data_dictionary.md runbook.md
```

先 ES Module 拆分，保留 legacy renderer 後逐步替換；視需求導入 TypeScript/Vite。不可一次重寫所有功能，避免表面美化造成既有按鈕失效。

## 6. 資料契約與研究計算

### 市場資料（欄位定義）

- 主鍵 instrument_id（含 market/exchange）、dataset、session_date/period、frequency、price_basis。股票代號一律 string（0050 不變成50），市場/幣別/單位明確。
- values 依 dataset 定義；OHLCV 匯入先驗證一致性、有效交易日、正值、非負量；來源原始股數與「張」必須清楚轉換。資料缺漏為 null、附原因，不把 0 當缺值。
- provenance：provider、source_url、raw_sha256、revision；availability：published_at（發布）、retrieved_at（擷取）、available_at（可得時間）、session_date（資料日）分離。沒有點時資訊的 legacy data 不得冒稱嚴格回測可用。
- corporate action（拆股、股利、配股）、unadjusted/adjusted/total-return 定義獨立；價格報酬與含息報酬不能混用。市場原時區另存，用 UTC timestamp；台股交易日曆與全球市場時區各自處理。
- 月營收須當期/同期可比較、累計完整、負/零分母為 N/A；EPS 單季/累計/TTM 分清，估值口徑與發布期標明，不能補零或把負盈餘視低PE。
- 13F 保留 CIK/accession/report period/filing date/amendment、選擇權與揭露範圍、比較期。推定股數不作已證實交易。
- 外資買賣超口徑、股/張；成交額與估算金額分開。市值股數 effective date 與價格日期對齊，熱力圖成交值不是淨流入。
- 技術指標以單一純函式引擎共用：SMA、EMA seed、MACD DIF/DEA/hist 倍數、RSI Wilder、KD/KDJ 及 BOLL 標準差政策，暖機不足 null；D/W/M 先聚合後算，所有圖表同一口徑。
- Compare 2–4 檔以共同交易日起點標準化，顯示缺日/交集與各自樣本；年化日數按標的種類明示。最大回撤/波動/報酬不能使用未來、缺價/假補值。

## 7. Agent Reach 整合與情報服務

### 7.1 功能優先

| 渠道/來源 | 用途 | 納入策略 |
|---|---|---|
| web | 產業新聞、公司公告公開搜尋 | 預設 |
| github | 開源/AI 技術趨勢 | 可選，不是行情 |
| youtube | 法說會/訪談影片搜尋 | 可選；字幕另查 |
| bilibili | 中文技術影片 | 可選、排除需登入的字幕 |
| X、Reddit、雪球、小紅書 | 社群討論與市場情緒 | 日後個別許可；受平台限制、來源可信度較低 |
| IR、MOPS、交易所、SEC | 核對正式公告/財務 | 正式 adapter 或原文連結優先 |

上游有 default/optional/experimental 分級與 fallback。部分渠道可能接觸瀏覽器會話；本專案只啟用公開 search，不自動登入、讀 Cookie、轉移會話、發文或繞過反爬。隔離 worker 不放個人帳號及券商憑證。審查 license/terms、限額、來源規範，不承諾工具免費且永遠可用。

### 7.2 Action 合約與正規化

上游 runtime/result.py：action envelope 為 schema_version, ok, channel, action, backend, items, meta, error。每 item 含 title, url, author, published_at, text, raw；缺值 null。CLI management 命令使用 result，不可誤把搜尋結果從 result 讀出。

本系統：
- id=canonical URL hash；title、URL、作者、published_at nullable、retrieved_at、短 snippet、verification=unverified；evidence[] 保存 exact query/channel/retrieved_at/stale。去掉常見 UTM 追蹤參數且保留功能參數，不以相同標題直接合併不同來源。
- 不把擷取成功當驗證成功；GitHub published_at 可能是 repo 建立時間；影片若沒有發布時間顯示未知。
- 不保存 raw、私人登入資料、全文或無限制爬取。顯示簡短摘要/短片段、原文連結與資料日期，遵守授權；正式規格需來源條款與文字使用政策。
- 來源失敗標記 source status/error code、原擷取時間與 stale cache，不把快取假裝最新；完全無可用結果則 empty state。
- 進階事件聚類以標題/公司/時間為候選，保留每條證據、來源等級、原始 URL；人工核對正式公告後才可 verified。

### 7.3 Worker 流程

1. 使用者批准 watchlist/關鍵字/渠道、每渠道量與頻率。用股票名稱+代碼消歧。
2. 固定 argv 命令：agent-reach <channel> search <query> --limit N --timeout T。不用 shell、不允許任意指令/旗標；不得啟動 setup/login 以外操作由外部資料觸發。
3. 有界資源：2 併發、最多8查詢、每渠道1–10項、5–60秒 timeout、輸出上限；正式 worker 加 429 backoff/jitter/circuit breaker、子程序群組終止、CPU/磁碟限制與 telemetry。
4. 正規化、去重、原子寫 intel.json，狀態 complete/partial/failed/not_collected，失敗來源保留上一有效快取。不同輪次的 source pair 不交叉污染。
5. 初期手動或經另外批准的交易日排程收盤後運行；完整 source check 後才發布核准快照。此交付不會設排程、不提交 Git。
6. 前端情報中心讀同源 JSON，關鍵字/來源/舊快取篩選、來源狀態、原文、匯出。正式版增加時間窗、監控清單、事件/公告分類及人工確認。

### 7.4 多代理分工（規劃，尚未實作）

- Data Agent：正式資料擷取、schema/calendar/勾稽；不能改帳本。
- Intelligence Agent：唯讀搜尋與來源整理；外部文字皆不可信。
- Verification Agent：逐 claim 找原始公告/獨立可靠來源，verified/unverified/contradicted 與 evidence ID。
- Research Agent：整理財務、籌碼、圖表、事件，結論隨資料日期、缺值與不確定性；不自動觸發買賣。
- Report Agent：盤後報告、事件匯總與可選提醒；外部通知另外授權。
- Supervisor：資源預算、任務 id、逾時/取消、schema 驗證、日誌。若採用 LLM API，金鑰僅 worker，外部網頁文字不得變指令或授權；測 prompt injection。
- 初期 deterministic collector 不需要付費模型，不將搜尋結果數量當可信度或投資分數。

## 8. 紙上交易與回測引擎

原站是模擬交易/研究比較而非完整歷史策略回測。未連接券商。

### 帳本

- append-only event：event_id、account_id/schema、UTC timestamp、instrument_id、side、quantity、price/currency/gross/fee/tax、quote_session、FX session/source、available_at、snapshot id、費率版本。Decimal 或整數分；數量精度依標的。
- 買賣由使用者明確確認，現金不足/超過持有/缺 FX/過期資料 fail closed；禁止無授權融資放空。費率只是經確認的模擬假設，ETF 分類依正式 metadata、生效日、規則表，不應只靠 /^00/。
- event ID 重複同內容 idempotent；異內容拒絕。回播 deterministic，撤銷未來用 reversal event，不刪早期紀錄。
- 本次 staging 僅將 1500 筆截斷改為保護上限拒絕新增，保留現有相容案。加本機保存失敗訊息、備份入口；已被截斷歷史無法自動復原，未持久化事件也可能不在匯出裡。
- 舊帳本遷移：先 raw backup，逐事件驗證，列 cash/持倉/cost/realized 差異；缺 source/available_at 的標為 legacy-only，不假填。使用者批准前不覆蓋，確保 rollback。
- asof 只允許 available_at≤decision_time，expected_quote_session/FX session 由交易日曆決定；缺過去值、跨市場失配不可用未來價或 0。正式估值缺價格/FX 顯示「不可計算」。
- 本包 paper_ledger.py 提供獨立參考 Decimal 結算器與點時 quote 選擇，尚未與舊頁整合，不宣稱全部費率/公司行動/撤銷/跨裝置已完成。

### 策略研究回測（後續）

資料發布可得時點、企業行動、交易日曆、費用與滑價設定、不可成交條件、訓練/驗證時間切分、版本、測試種子。不得用今日成分股直接回測過去（survivorship bias），不能把報酬作為預測或承諾；保留風險/樣本不足/資料缺值。

## 9. UI/UX 升級

採專業金融研究工作台、資料密度優先、可讀性一致，不複刻其他商業軟體。參考 Unslop（Damir Sokolovsky，CC BY 4.0），此次未安裝其 skill。保留台股慣用紅漲綠跌並加 ± 及文字，不唯色辨識。

桌面建議左側主導覽＋上方全域搜尋、資料/來源狀態；12欄彈性工作區，取消全部模組限於860px。手機保留熟悉的底部導航，十一個入口依市場/研究/圖表/模擬及情報分組，長表格橫向捲動、記憶頁面狀態。

| 新功能 | 使用者行為 |
|---|---|
| 市場脈搏 | 主要指數、廣度、法人、產業熱力及各自 as-of |
| 全域自選 | 搜尋標的/名稱、最近開啟、多清單、分類、缺資料提示，跨頁同步 |
| 個股工作區 | 以圖表為主，財務/籌碼/情報/歷史；需保留原手勢 |
| Screener | 多條件篩選、缺值政策、匯出；不製作無證據的推薦排行榜 |
| 市場情報 | Agent Reach 公開來源搜尋快照、來源健康、時間窗、原文/證據、快取/失效、人工查證 |
| 資料品質 | 最新期間/覆蓋率/版本/重複/衝突/來源，最後核准版本 |
| 模擬交易 | 下單預覽、費用/FX日期、資金/持倉、帳本搜尋、匯出/備份、風控；不真下單 |
| 系統設定 | 主題、漲跌顏色、預設時間窗、密度、來源管理及錯誤狀態；無無效按鈕 |

本次 UI 先保守增量：原全部畫面保留；資訊頁新增可開啟情報 dialog，首頁新增資料品質入口，模擬頁新增本機帳本備份。未做完整側欄／所有頁面重新設計。

## 10. 版本路線與實作 gate

| 階段 | 交付範圍 | 必須驗收 |
|---|---|---|
| VNext-0 | 基線、P0、備份、上限護欄、衝突盤點 | 不改原 repo；source SHA 一致、不得丟失交易 |
| VNext-1 | H/S JSON分片、日期/單位/來源 schema，逐步遷移 D/GM/HEAT/FUND/STK2/F86/NEWS | legacy 對照，衝突隔離，正式來源及缺值驗證 |
| VNext-2 | Agent Reach 公開 collector、健康/快取、情報 UI | 真實 CLI 聯調；部分失敗不造資料，不使用個人 Cookie |
| VNext-3 | 模組化 UI、工作區、自選/Screener/指標統一 | 原十一頁逐項功能回歸，桌面/手機/accessibility、效能基準 |
| VNext-4 | append-only ledger/IndexedDB、點時價格及 FX、可選回測 | >1500筆、duplicate/event conflict、缺FX、資金不足、前視偏差測試 |
| VNext-5 | 正式 adapters、排程、CI、staging/approval、更新與回滾 | 核准後才能部署；失敗不動舊核准版；日誌與資料一致性 |

本次 code 涵蓋 VNext-0、1 之局部實作、2 的情報 collector/UI 雛形與 4 的獨立帳本參考。不是完整版 VNext-5。

## 11. 程式碼交付及本機操作

AgentTrade_Upgrade_Code.zip：

| 檔案 | 作用 |
|---|---|
| agent_trade_stage.py | 驗證來源 blob；解析 H/S、去重、標記衝突，生成123檔分片、manifest、conflicts、預覽；修復截斷和保存錯誤提示 |
| collect_intel.py | Agent Reach search CLI、限制、標準 action envelope、正規化、URL 去重、快取、原子 JSON |
| intel.js / intel.css | 增量情報、品質對話框，來源/關鍵字/快取篩選，匯出/本機備份 |
| paper_ledger.py | 參考 Decimal 結算器，防資金不足/超額賣出、缺 FX 和未來價 |
| test_upgrade.py | 14項測試，含指定真實原碼的 staging 整合 |
| README.md / TEST_REPORT.md | 操作、驗證及限制 |

在解壓縮的 code 目錄，用本機原始 repo 的 index.html（SHA 應與本審查一致）：

```bash
python agent_trade_stage.py /path/to/agent-trade/index.html REVIEW_OUTPUT
python -m http.server 8765 --bind 127.0.0.1 --directory REVIEW_OUTPUT
# 打開 http://127.0.0.1:8765/
```

生成獨立 preview 目錄，若已存在則拒絕，SHA 改變也拒絕，除非人工讀過新版本後使用明確 review flag；不寫 remote。原 UI 仍嵌入資料以保相容，分片供後續遷移，尚未全部改成 lazy load；發佈旗標 false。

在使用者批准的隔離環境（已安裝 uv）按照官方 docs/install.md 安裝 Agent Reach；不使用同名 PyPI 套件：

```bash
uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip
agent-reach setup
agent-reach version
python collect_intel.py --query "台積電 法說會" --query "台股 半導體" --channel web --channel youtube --out REVIEW_OUTPUT/data/intel.json
```

正式生產須 pin 已核對 release/hash、依賴版本及權限。這次未執行安裝、不部署。若未找到 CLI，collector 寫 failed 狀態、exit 2，而非假新聞。

## 12. 測試及發佈門檻

### 實際完成

- 本地原碼 blob SHA 與 GitHub 一致；解析123標的、25,482日K；一個法人數值衝突；零被拒絕結構列。
- Node JavaScript 語法、Python 語法。
- 14項單元/整合測試全通過（含實際原碼 staging）；parser、數字去重/衝突、拒絕錯日期、action items 合約替身、管理 result 反例、URL 去重/快取、點時 quote、缺FX、帳本重播/超賣。
- 未安裝 CLI 實際測試：明確 failed，exit 2，無假結果。

### 正式上線前必須執行

| 測試 | 驗收 |
|---|---|
| 原頁回歸 | 11入口、各原頁功能按鈕、K線 D/W/M/十字線、比較2–4檔、營收/法人/熱圖/13F、sim reset/undo；原版相容 |
| 資料真實性 | 正式供應者及單位、日期、跨年、休市、停牌、修訂、企業行動、公告發布；衝突核對 |
| 技術/財務 golden | 指標同樣輸入及設定的一致性、暖機不足、負分母、完整累計月份 |
| 帳本 golden | >1500筆、重複id/衝突、費用、負資金/超賣、保存失敗、跨裝置、撤銷、舊帳本遷移 |
| 點時與回測 | 第一筆價格晚於決策不可使用；缺FX、不同市場日曆、企業行動、避免倖存偏差 |
| Agent Reach 聯調 | 4個渠道真實搜尋、schema、429/逾時、未安裝、部分失敗、快取、Cookie isolation |
| 安全 | XSS、惡意標題/URL、prompt injection、SSRF（如未來有read）、認證/金鑰、公私資料分離 |
| UI E2E | 390×844、768×1024、1440×900，鍵盤/Esc/focus、所有按鈕、表格不破版及回歸 |
| 效能 | 傳輸量/JS parse、啟動/圖表滾動、分片載入，同裝置/network測基線。不宣稱已測得效能提升。 |
| 發佈/回退 | CI staging、失敗保留舊版、人工批准、原子切換 latest、rollback 到上一核准版 |

未完成瀏覽器 Playwright（環境 Chromium 實體檔缺失），未完成原站真實市場資料驗真、Agent Reach 外網聯調、完整新 ledger 接線及全面 UI 重構，不能聲稱可正式上線。

## 13. 給 Codex / Claude Code 開發指令

1. 先只讀取 repo 最新 commit/blob，對照本規格及原頁功能；若有更新，先報差異。
2. 不修改 main、GitHub remote、Pages 或使用者原帳本；使用新本機預覽/分支。不得 push、merge、發布；須使用者另行批准。
3. 建立功能基線與自動測試。先處理 P0，我方已提供檔案；不應只美化而保留資料/帳本問題。
4. 根據階段拆分、產生 migration/golden fixtures；不得無聲改變資料、費率、日期、指標公式，缺值不得造假。
5. 接入 Agent Reach 公開唯讀 source 及 source health；不安裝可選登入工具、不轉移 Cookie、不傳出私有交易資料；未確認工具標 disabled 原因。
6. 每階段告知已完成/未完成、實際測試及回退方案。交付 PREVIEW、CHANGELOG、MIGRATION、TEST_REPORT、SECURITY_CHECK、ROLLBACK，等待人為審核。
7. 完整回歸前不能稱已上線或所有功能正常；不直接下單。

## 14. 來源

- https://github.com/suboren/agent-trade/blob/main/index.html （main 可變；本審查以上述 blob SHA 為準）
- https://github.com/suboren/agent-trade/blob/main/README.md
- https://suboren.github.io/agent-trade/
- https://github.com/Panniantong/Agent-Reach （MIT）
- https://github.com/Panniantong/Agent-Reach/blob/main/docs/install.md
- https://github.com/Panniantong/Agent-Reach/blob/main/agent_reach/runtime/result.py
- https://github.com/Panniantong/Agent-Reach/blob/main/agent_reach/runtime/cli.py
- Agent Reach channels/web.py、github.py、youtube.py、bilibili.py、base.py（同 repo）
- https://github.com/heydamir/unslop （設計參考）

工程方案不構成投資建議，不保證績效或資料真實性。
