# Agent Trade × Agent Reach：獨立審查程式包

**不會更新原站或 GitHub。** 本包是增量預覽及後續架構開發基線，未完成全面重構。完整規格另見 AGENT_TRADE_AGENT_REACH_ARCHITECTURE.md。

## 使用

使用 Python 3.10+（測試使用 Python 3.12），不需額外 Python 套件。把原 repo 的 index.html 另存本機。核對本次 audited Git blob SHA 為 1d33742a5875f57d41ed2b1a94daa4d7655296ca。

在解壓縮後的資料夾執行：

```bash
python agent_trade_stage.py /path/to/agent-trade/index.html REVIEW_OUTPUT
python -m http.server 8765 --bind 127.0.0.1 --directory REVIEW_OUTPUT
```

瀏覽 http://127.0.0.1:8765/ 。預覽中的原畫面與資料保留；資訊頁有 Agent Reach 按鈕，首頁有資料品質按鈕，模擬頁有本機帳本匯出。注意：不同 origin 的 localStorage 不共享，preview 看不到其他網域的帳本，不需也不應複製敏感資料。不要將私有帳本放入 GitHub。

若原碼改版，SHA 驗證會停；人工審查變更後才考慮 --allow-other-reviewed-blob。任何缺少 patch anchor 亦會停止。已有 output 資料夾則重選名稱。

## Agent Reach

遵循官方 https://github.com/Panniantong/Agent-Reach/blob/main/docs/install.md 。不要使用同名 PyPI 套件。只在使用者批准的隔離環境安裝，確認沒有私人 Cookie/投資帳戶等。先有 uv，再執行：
```sh
uv tool install https://github.com/Panniantong/Agent-Reach/releases/latest/download/agent-reach.zip
agent-reach setup
agent-reach version
python collect_intel.py --query "台積電 法說會" --channel web --channel youtube --out REVIEW_OUTPUT/data/intel.json
```
實際搜尋取上游 action 頂層 items（不是管理命令 result）。搜尋結果為待查證公開資訊，非正式行情資料。可選公開渠道 web/github/youtube/bilibili，拒絕其它渠道；不要求帳號、不自動登入、不從網頁執行指令。CLI 缺少時保留明確 failed 狀態及舊快取（若存在），exit 2。CLI 可能因上游配額/服務改版失敗。

目前採用靜態情報快照，不提供即時前端搜尋 API；collector 收集後在前端按「重新讀取快照」。本包未提供自動更新正式市場行情或部署 CI。

## 測試

```sh
python test_upgrade.py
# 實際原碼測試需指定 source 路徑
AGENT_TRADE_AUDITED_HTML=/path/to/index.html python test_upgrade.py
node --check intel.js
```
Windows PowerShell 可使用 $env:AGENT_TRADE_AUDITED_HTML="C:\path\index.html" 後執行測試。

- paper_ledger.py 為獨立、可測試的參考引擎，未接原站。
- audited_manifest.json / audited_conflicts.json 為本次審查摘要，非真實市場資料驗證或正式發佈檔。
- 預覽阻止舊帳本繼續截斷，並提示儲存失敗；舊版曾刪除的資料無法自動恢復。未持久化交易不一定在本機備份中。
- 預覽保留原 UI、資料与其餘功能，分片目前供遷移與稽核，未全面改成 lazily-loaded 前端。
