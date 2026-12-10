# 極限片模擬台：每月更新流程

Artifact: https://claude.ai/artifact/CA7wZdMzPNnNJqKfamRrQx （頁面 maxicard.html；圖庫 JSON 依國家放在 tw/ 和 jp/）
現行檔案：site/
- maxicard.html、meta.json（{updated, tw, jp} 兩段說明文字）
- tw/：marks.json、stamps-index.json、stamps-YYYY.json
- jp/：marks.json（小型印＋風景印）、stamps-index.json、stamps-YYYY.json（特殊切手全張）
- jp-src/：日本原始清單（小型印原始資料、已選風景印、切手清單與 PDF 尺寸）
環境需允許 www.post.gov.tw 與 www.post.japanpost.jp（日本郵便一律用 https 直接網址，不要跟隨轉址，http 轉址會解析失敗）。
腳本在 scripts/。日本腳本裡的 B= 是當時的 scratchpad 路徑，執行前改成自己的工作資料夾。

## 台灣郵戳（保留近一個月＋已公告場次；臨局後10天內可補蓋，一個月剛好）
1. 臨時郵局：Philately/index.jsp?ID=507&year1=..&month1=..&date1=..&year2=..&month2=..&date2=..&PreRowDatas=100&topage=1（2026-12 起年份要用西元，例如 year1=2026；用民國年會回傳空白清單）
   紀念戳：同參數 ID=506。範圍：今天-30天 ~ 今天+30天。
2. scripts/scrape.py 抓詳細頁與戳圖（讀 l507.html / l506.html）。
3. 尺寸印在戳圖右側直書「(郵戳尺寸:直徑3.6公分)」，要把右側那條裁出來拼成一張圖，逐張用眼睛讀，填入 build.py 的 SIZES。沒標示的用 36mm 並標 sizeKnown=false。
4. build.py 會裁掉右側文字、去白底、轉 webp；輸出的 mark 物件併入 tw/marks.json（以 id 去重），刪掉 end 早於今天-30天的。
5. 處理完做一張預覽圖檢查裁切。

## 台灣郵票
1. scripts/stamps5.py OUTDIR <今天-60天> 抓新發行（郵票寶藏 ID=2801 各類別 / ID=2803 詳細頁）。
   尚未發行的新郵不在郵票寶藏裡，要從 Philately/index.jsp?ID=50101（新郵介紹）抓。
2. scripts/build5.py（已改成矩形裁切，不去背；使用者 2026-11-28：去背會吃掉郵票裡的白色）：標題 .10/.20… 是大版張略過；「x.1-x.6」是聯票，依票幅切成單枚；小全張用張幅。
   深色背景的原圖要先裁掉黑邊再切聯票；整版張（例如 D729 二十四節氣）要手動框格。
3. 併入 tw/stamps-YYYY.json（以 id 去重），更新 tw/stamps-index.json 的 count。
4. 小全張：跑 scripts/tw_sheet_cuts.py site/tw 快取資料夾，從郵票寶藏的「票幅」補上 cuts（網頁裁切視窗的尺寸選項）。
5. 小全張整張保留在每套最上面（使用者 2026-11-28 改口：自動切點不一定準，整張要留著讓他自己裁），另外也放自動切的單枚：scripts/tw_grid.py 產生每毫米 8 px 的格線圖，用眼睛讀每枚的方框（mm），填進 scripts/tw_cut.py 的 B 表，跑完看 cutprev.png 預覽。切好的單枚 id 為 <原id>_c<n>，小全張的 cuts 依切出的尺寸設定。
   切不出來的（異形或看不出齒孔：B356 國父、D765 咖波、D766/D772 恐龍）保留小全張，網頁用裁切視窗。
6. 注音符號郵票（D733/D743/D746/D747）是手動裁切（id 結尾 _z1.._z10），重建 2023/2024 檔時要保留。

## 日本小型印（保留到郵寄截止日或使用期間結束，取較晚者）
1. scripts/jp_small.py OUTDIR 今天：翻 /enjoy/culture/stamp/small/index.php?p=N（每頁10個，依開始日新到舊），
   解析 table.k_waku；備考裡「※2026/12/14(月)到着分まで」是郵寄截止日 deadline。保留 max(end, deadline) >= 今天。
2. scripts/jp_marks.py small.json out.json：去白底成透明、預設圓形直徑 32mm（變形以長邊 32mm 標「尺寸估計」）。官網沒有尺寸。
3. 與 jp/marks.json 裡 cat=風景印 的項目合併後寫回 jp/marks.json。網頁也會自動隱藏截止日已過的。

## 日本風景印（只收使用者指定的郵局，不做全國）
1. 搜尋：POST /enjoy/culture/stamp/fuke/result.php，keywords=局名、pref_id=、btn_yes=検索；詳細頁 detail.php?id=N。
   同名局很多（例如上野、大谷），要依縣確認。圖片把 _thum 去掉可取原圖（約 280px）。
2. 已收：士別、蔵宿、明石、上野（東京）、柚野、大谷（宮城）、江部乙、横手、亘理、燕、中西別；2026-11-28 加：三島幸原（靜岡）、狼煙（石川）、二井宿（山形）、古河（茨城，非古河中田）、本郷四、本郷（東京）、領内（三重）、鈴蘭、月形、札幌円山（北海道）、東山（岩手，一關市）、牟岐（德島）。三島幸原、二井宿是異形印。月形用 keywords+pref_id 搜不到，要不帶縣搜尋。「岩井」尚未確認是哪一局。
- 整縣抓取（2026-11-28 試過宮城）：POST result.php keywords=&pref_id=N&btn_yes=検索 只給前 40 筆與總數（宮城 275 件含廃止）；分頁用 item.php?pref_id=N&keywords=&page=K（每頁 40）。清單 <dd class="abolition"> 寫「YYYY/M/D廃止」「…廃止予定」「…使用開始」，沒寫＝使用中。縮圖 *_thum.jpg 去掉 _thum 是 280px 原圖。pref_id 依 JIS 順序（北海道1、宮城4、東京13）。
- 增量更新：風景印首頁的「風景印新着情報」列出新開始、廃止予定、廃止的局，每月只看這頁即可。
- 容量：全國約一萬枚 × 約 20KB ≈ 200MB，超過 artifact 單版 256MB/511 檔的實際可用量；要做就每縣一個 JSON 延遲載入，只收使用者指定的縣，全國等搬到 GitHub Pages。
3. scripts/jp_fuke.py sel.json out.json：預設直徑 36mm；亘理、中西別是變形印，手動標「尺寸估計」。

## 日本特殊切手（收錄 2025-01-01 起發行的全部，依發行日分年；使用者 2026-11-28 指定，不要刪舊）
1. 清單：/enjoy/culture/stamp/archive/json/stamp.json（有 BOM，用 utf-8-sig）。key 的年份是會計年度資料夾，年份請用 date 欄。
2. 每套的頁面 archive/<資料夾>/<月日_序>/ 內有 sheet1.jpg、sheet2.jpg…（全張高解析），info.pdf 有「小切寸法」「シート寸法」。
3. scripts/jp_stamps.py 用 pdftotext 讀尺寸，並以圖片長寬比對到正確的シート寸法；scripts/jp_build.py 以每毫米 5 px 存成全張項目（sheet=true，cuts=[{w,h,round}] 由 scripts/jp_cuts.py 從「小切寸法／小切・印面寸法」讀出，網頁裁切視窗用它做尺寸勾選）。
   說明書標籤有時寫成「小切・印面寸」換行「法」，jp_cuts.py 以「小切」開頭判定。
   年賀切手（例如 2025_1030、2026_1102_01）的圖是單枚，不是全張，要特別處理。
   兩種面額各一張全張時（売価欄有兩欄），說明書尺寸也分左右兩欄：高面額（110円）那欄配 sheet1，低面額（85円）配 sheet2；只有一欄時兩張共用。jp_cuts.py 依欄位位置自動分。
4. 高解析圖（2026-11-28 使用者要求）：跑 scripts/jp_hires.py site jpst/sizes.json jpsheet，產生 jp/hi/<id>.webp（每毫米 12 px，原圖不夠就用原圖），並在項目加 hi 欄位；發布時 files 要帶上新的 jp/hi/*.webp。清單縮圖仍用內嵌的 5 px/mm 小圖。
5. 網頁上點全張會開「裁切單枚」視窗，使用者自己框出想要的那一枚，尺寸依全張實際比例自動換算。

## 免費網頁空間版本（GitHub Pages 等）
maxicard/static/ 是可直接上傳的靜態版（2026-11-28 建），用 `python3 scripts/build_static.py site static` 從 site/ 重建，說明在 static/README.md。
重建前先確認 site/maxicard.html 的 sharedCrops 跟線上一致。靜態版沒有「分享給大家」，下載改用一般瀏覽器下載（ASCII 檔名）。舊的 github/ 資料夾和 zip 已刪除。

## 裁好的單枚（共用）
- 任何人在裁切視窗勾「存成單枚」，先存在自己裝置的瀏覽器（localStorage），列在該小全張底下「我裁的單枚」。
- 網頁擁有者按清單上方「分享給大家」，網頁會用 artifact 能力把自己重新發布一次：抓 src/page.html（頁面原始碼），把單枚資料塞進 <script type="application/json" id="sharedCrops">，所有人都看得到「裁好的單枚」。不需要登入（2026-11-28 使用者不要登入，所以拿掉了 db、user）。
- **重要：之後從 Claude 發布 maxicard.html 前，先用 Artifact read 讀線上版本，把 id="sharedCrops" 裡的 JSON 搬進要發布的檔案，否則使用者分享的單枚會被蓋掉。** src/page.html 要跟 maxicard.html 一致，但 sharedCrops 保持 []，一起發布（contentType text/plain）。
- capabilities 保持 {downloads, artifact}；重建資料時小全張 id 不能改。

## 發布
Artifact publish：file_path=site/maxicard.html，url=上面的 artifact，files 帶上有變動的 JSON（路徑 tw/… 或 jp/…）。發布後回報新增幾個郵戳／郵票、哪些頁面失敗。

## 操作手冊
網頁版 site/manual.html（圖在 site/manual/），模擬台右上「操作手冊」按鈕另開分頁。PDF 版 極限片模擬台操作手冊.pdf 由 手冊圖/manual.html 用 手冊圖/pdf.js 產生；截圖腳本 手冊圖/shot.js。改版面時兩份一起改。
獨立網址（給大家分享）：https://claude.ai/artifact/ABQCafT7xUe1JiBVcqYMW5，手冊改版時用同一個 site/manual.html 重新發布。

## 風景印待確認清單（2026-11-28）
使用者給的預計索取清單在 site/jp-src/fuke-wishlist.txt（已去重、淺草→浅草等正規化）。scripts/jp_fuke_search.py <清單> 逐一搜尋：同名且啟用中只有一間就直接加，多間就暫緩等使用者指定縣。
使用者喊停時只跑到「山形旅籠町」：已加 西荻窪、岩美蒲生、曽根(福岡)、三戸、温湯、熊本城東、大島松原、亀津、彦根、八幡浜、山形旅籠町。
同名多間待確認：瀬戸(愛媛/愛知)、豊島(東京/広島/香川)、向島(東京/広島)、山形(鳥取/長野)、西川(和歌山/山形/新潟)、千歳(大分/東京/北海道)、富岡(熊本/福島/静岡/群馬)、前田(秋田/北海道)、小木(新潟/石川)。本郷已收東京。
找不到：国立駅（可能叫別的名字）、彦根平田（沒有風景印）。
從「福住」起（清單第 24 個之後）還沒搜尋，等使用者說可以再跑。

## 日本郵戳檔案拆分（2026-11-28）
- jp/marks.json 現在只放小型印；風景印在全國資料庫 jp/fuke/NN.json。（jp/fuke.json 已於 2026-12-10 移除，原本手選的 34 個搬到 data-src/owner-picks.json。）
- 圖片壓縮：郵戳 webp 用 quality=70, alpha_quality=60, method=6（肉眼看不出差別，大小約原本 1/3）。jp_marks.py / jp_fuke.py 產出後要用這個設定重新編碼。
- 更新小型印時直接覆寫 jp/marks.json。

## 索戳信（2026-11-29 加，台灣中華郵政版）
- 頁面 site/letter.html（另開分頁），發布時 files 帶 letter.html。模擬台右上「寫索戳信」連過去，工具列「儲存這張模擬」把目前的模擬圖存進瀏覽器。
- 2026-11-30 起大資料改存 IndexedDB（資料庫 maxicard，store kv，key 同下列名稱：maxicard.sims、letterMarks、letterDraft、notes）；舊 localStorage 的會在第一次開啟時合併搬過去再刪掉。寄件人、常用郵局、列印選項仍在 localStorage。兩頁用 BroadcastChannel('maxicard') 互通。索戳信頁有「備份到檔案／從備份檔還原」（JSON）。**改版時不要改這些 key 或資料格式；要改就寫搬移，不能清空。**
- 原本資料都在使用者瀏覽器 localStorage：maxicard.sims（儲存的模擬圖 jpeg＋用到的郵戳 id）、maxicard.letterMarks（郵戳圖副本，臨局戳從圖庫下架後仍可用）、maxicard.sender（寄件人）、maxicard.letterDraft（信的草稿）、maxicard.offices（印過的收件郵局，下次可從「常用郵局」帶入）。
- 使用者 2026-11-29 第二輪：拿掉右上「1/2 · 戳名」標籤和最下面「本信共 N 疊」總表（一間郵局一疊，不是一欄一疊），改在戳名後面寫「× N 枚」。標示線改黑色（黑白列印），每張模擬片可勾選要不要標示，線連到郵票外框／郵戳外圈，不連中心；儲存時要記 items 的 w、h、rot。
- 「黑白預覽」按鈕（模擬台工具列、索戳信預覽右上）：只用 CSS grayscale 改畫面，下載 PNG 和列印都不受影響（使用者多半黑白印）。
- 便條紙模擬圖（2026-11-30）：索戳信頁「便條紙模擬圖」區，兩個預設：10 格 83×55 mm（使用者便條紙量約 8.3×5.5 cm）、8 格 97×65 mm，另可自訂，「等比例」勾選時改寬高另一邊跟著變、虛線剪裁，直式圖自動轉橫、contain 不裁切，可彩色印（黑白預覽不套用）。圖來源：儲存的模擬或上傳（可多選），每張可設份數。存在 localStorage maxicard.notes。列印選「便條紙圖」或「全部」。
- 「存成圖片」（2026-11-30）：artifact 的下載只有登入的組織成員能用（使用者和朋友都不行），所以主要出口改成把每頁 A4 轉成圖片（索戳信、標籤 html2canvas 2.5 倍；便條紙每毫米 12 px 直接畫）顯示在全螢幕，長按存相簿／分享。備份到檔案也會被同樣限制擋住。真正要列印與下載正常，要搬到 GitHub Pages 等自己的網址（static/）。
- 「下載 PDF」（2026-11-30）：手機在 claude.ai 框架裡 window.print() 沒反應，所以頁面自己做 PDF。索戳信、地址標籤用 html2canvas 1.4.1 轉圖（2.5 倍）塞進 jsPDF 2.5.1 的 A4 頁；便條紙頁直接用 jsPDF 畫（原圖畫質、尺寸精準）。兩個函式庫從 cdnjs 延遲載入。下載順序：artifact downloads 能力 → 分享選單 → 一般下載連結。模擬圖上的「郵票／郵戳」字改成 HTML（html2canvas 畫 SVG 文字不可靠）。
- 規則：一顆戳一欄；欄內 1～3 張模擬片各填張數（空白會提醒，再按一次照樣印）。1 欄＝整張 A4 大字；多欄可選「每種一張 A4」或「兩種合併一張 A4」。
- 內建收件郵局只有使用者標籤上確認過的三間（臺北北門 營業管理科、桃園成功路 集郵服務中心、臺中民權路 集郵服務中心）；其他從郵戳的「郵件請寄」文字自動解析，使用者補完後會記住。信封第一行預設「城市 901 支」。
- 模擬圖排版（2026-11-30 改）：信中間空白處像便條紙一樣排格子，每格預設 83×55 mm（「信上模擬圖的大小」可改、可等比例），直式片用直的格子，每張下面寫「× N 張」。排不下接到下一張 A4（「（續）…蓋戳位置圖示」）。模擬台儲存時會記下郵票、郵戳位置（sims[].items），信上用紅線拉出「郵票」「郵戳」標示；舊的儲存沒有位置資料，要重新存一次。預覽用 transform 縮放（iPhone Safari 的 zoom 會把圖縮成縮圖）。
- 日本風景印／小型印版：TYPES 裡已留 fuke、kogata 兩種（目前停用），等使用者給模板再補文字與欄位。


### 日本版索戳信（2026-12-03）
- 種類選「日本風景印／日本小型印」。文字照使用者模板：風景印「{局} 御中」＋<風景印記念押印のお願い>；小型印「{局} 記念押印担当 様」＋小型印名（底線）。之後列 ＊押印日付（空白＝不指定）、＊台数（總和）、每個方位一行「＊切手の{上下左右/左上…}に押印 × N」，模擬片放下面當位置示意（方位由模擬片上郵票和郵戳相對位置自動判斷，可改）。不附圖的方位（收集戳片用「切手の右下」）用「＋ 加一個方位」。結尾どうもありがとうございます＋<連絡先>：姓名 (英文姓名)、郵遞區號、「台湾 」＋地址、電話 0 開頭轉 +886。
- 信封（地址標籤頁）：To: 日本 (Japan) / 〒 / 住所 / 風景印「{局} 御中」＋「風景印押印依頼在中」紅字；小型印「{局}」＋紅字「{担当} 様」。
- 小型印 郵頼送付先：jp_small.py 的 mailto() 從備考全文抓（多局時挑同局那一段、多日期挑同日期），存 mail={zip,addr,office,attn}，jp_marks.py 帶進 jp/marks.json。抓不到時只帶局名，頁面提示自己確認。
- 模擬台「無明信片（只畫框）」：背景改白底黑框；「沒有郵票圖：用框代替」：方形／圓形框寫面額（台灣「X元 郵票」、日本「X円 切手」），是一般郵票物件，可儲存、下載 PNG、放進索戳信。

## 臨局戳狀態（2026-12-02）
網頁的 TODAY 改成瀏覽器當天（Asia/Taipei）計算，不再寫死日期。台灣臨時郵局／紀念戳顯示「M/D～M/D 狀態」：區間＝start 到 (end 或 start)+10 天（TW_MARK_DAYS），今天在區間內＝啟用中，之前＝尚未啟用，之後＝已過期（灰色）。build.py 仍刪掉 end 早於今天-30 天的。
日本小型印：jpMail() 以 deadline（沒有就用 end）為截止日，今天≤截止日＝已啟用，否則已過期；建議寄件＝截止日−10 天（JP_SEND_DAYS，使用者：台灣平信約 12 天、急件 7 天，折衷 10 天），過了顯示「已過，請用急件」。小型印排序：未過期在前，依截止日由近到遠。

## GitHub Pages 版（2026-12-04 起）
- Repo：kl543123-source/Maxicard-simulator，網址 https://kl543123-source.github.io/Maxicard-simulator/
- repo 的 site/ 就是網站（index.html＝build_static.py 產生的靜態版）。改完 push 到 main 會自動發布。
- 每日自動（daily-update.yml）：scripts/daily/tw_marks.py、jp_small_update.py、update_meta.py。自動加的台灣郵戳有 sizeAuto=true（OCR 讀的），讀不到的 sizeKnown=false，每月檢查時順便核對。
- 每月 Claude 更新：先 pull repo（郵戳以 repo 為準），更新郵票後同時 push 到 repo 並發布 artifact。
- 2026-12-04 加：每日也自動上架新郵票（scripts/daily/tw_stamps_update.py、jp_stamps_update.py），項目有 auto=true。台灣小全張只放整張（cuts 用票幅），單枚由每月裁切；日本年賀、比例對不上的全張會略過，看 Actions 執行摘要。每月更新時檢查 auto 項目即可。
- 2026-12-04 風景印資料庫接上模擬台：site/fuke.html（新分頁）每枚有「加入模擬台」，存在 IndexedDB 'maxicard.myFuke'，以 BroadcastChannel 'myFuke' 通知模擬台；模擬台風景印分頁＝fuke.json（原本手選的）＋myFuke，搜尋時另外列出資料庫結果（點選即放上並加入我的風景印）。從這版起 GitHub 的 site/index.html 直接修改，claude.ai artifact 版（maxicard.html）沒有這些功能。

## 選圖區整合（2026-12-04）
- 資料庫頁 fuke.html 已改成轉址到 index.html#picker；搜尋、節日月曆、切手與風景印資料庫都在模擬台下方的選圖區。
- 點圖多選 → 下方托盤「放上明信片」或「試搭」（一次一套，◀ ▶ 換，「就用這套」結束）。
- ⓘ 展開說明與原始頁面；搜尋仍比對說明與關鍵字。
- 2006–2012 舊頁面的全張圖是 .gif（檔名 seet），爬蟲已支援；有些只有約 210 px 小圖，只能看不能放。
- 過期郵戳每天自動刪除（2026-12-04 起）：台灣臨局/紀念戳最後一天 +10 天後、日本小型印郵寄截止日過後，由每日 Actions 移除。

## 擁有者「我挑的」郵戳（2026-12-10）
- 標籤清單在 data-src/owner-picks.json（不在 site/，不會部署到 Pages；repo 是公開的，所以在 GitHub 上仍讀得到）。格式 {v, note, marks:[...]}：風景印存完整資料（img 指向 jp/fuke/img/），小型印只存 id/名稱/日期。
- 網頁只有在瀏覽器存了擁有者 GitHub 金鑰（localStorage maxicard.ghToken）時才用 GitHub API 讀這份清單，並在小型印/風景印卡片右上角顯示 ☆/★；按了 1.5 秒內的變更合成一次 commit 寫回 main。郵戳分頁多一個「★ 我挑的」，風景印的都道府縣選單第一項變「★ 我挑的風景印」。
- 訪客看不到：風景印選單第一項是「我加入的風景印」（自己瀏覽器的 IndexedDB maxicard.myFuke），空的時候顯示提示。索戳信頁的風景印清單也一樣（myFuke＋擁有者才有的我挑的）。
- 小型印過了郵寄截止日會被每日更新從 marks.json 拿掉，標籤還在但不會再顯示。
