# 開發驗證紀錄（2026-12-20）

| 項目 | 實際結果 |
|---|---|
| GitHub index.html 下載 | 1,602,653 bytes，Git blob hash 一致 |
| 實際原碼 staging | 通過，輸出獨立 preview，123 檔 JSON，publish_approved=false |
| H/S 解析 | 25,482 筆有效唯一日K；正常結構，1筆法人數值衝突待核對 |
| Python compile | 通過 |
| Node intel.js syntax | 通過 |
| test_upgrade.py | 14/14 通過（設定實際原碼路徑） |
| CLI search schema | 以可執行測試替身模擬官方 action items envelope、拒絕 management result；通過 |
| CLI 缺少測試 | 實際輸出 failed 狀態、空結果、exit 2 |
| 真實 Agent Reach 搜尋 | 未執行，CLI 未安裝 |
| 原市場資料實際逐筆驗真 | 未做，需正式提供者對照 |
| GUI Playwright / 視覺回歸 | 未做，環境無 Chromium 實體檔 |
| 新 ledger 與舊 sim UI 完整整合 | 未做；提供參考核心與原帳本上限護欄 |
| 發佈 / 推送 / 修改原 repo | 未執行，遵守要求 |

測試替身數值/網址僅供測試，未植入正式介面。原站行情維持原快照。預覽只用於開發審查，不宣稱可正式部署。
