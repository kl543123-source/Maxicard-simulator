# 極限片模擬台

網址：https://kl543123-source.github.io/Maxicard-simulator/

- `site/`：網站本體（GitHub Pages 直接發布這個資料夾）。`index.html` 是模擬台，`letter.html` 索戳信，`manual.html` 操作手冊，`tw/`、`jp/` 是圖庫 JSON。
- `scripts/`：爬蟲與整理腳本（中華郵政、日本郵便）。`scripts/fuke_all/` 預留給之後的全日本風景印爬蟲。
- `data-src/jp/`：日本原始清單（小型印原始資料、已選風景印、切手清單與尺寸）。
- `docs/UPDATE.md`：完整更新流程。
- `.github/workflows/deploy.yml`：`site/` 有變動就自動重新發布。
- `.github/workflows/daily-update.yml`：每天台灣時間凌晨 3:00 自動抓新的台灣臨時郵局／紀念戳（尺寸用 OCR 讀戳圖右邊的字，讀不到先用 36 mm）、日本小型印、台灣新郵票（單枚、聯票平均切、小全張整張）、日本特殊切手全張，有變動就存回並重新發布。也可以在 Actions 頁籤按「Run workflow」手動跑。
- 自動加的項目有 `auto: true`。小全張切單枚、年賀切手、比例對不上的全張，由每月的 Claude 更新處理。

圖片著作權屬中華郵政股份有限公司、日本郵便株式會社及各原權利人，僅供個人非營利模擬使用。
