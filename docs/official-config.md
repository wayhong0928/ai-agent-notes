# Claude Code 設定總覽

> 查證日期：2026-12-24。

這頁講怎麼寫好 CLAUDE.md，也就是你給 Claude Code 的說明檔，以及它沒照做時怎麼查。設定檔、權限這些細節會隨版本改，最後一節列出官方文件的位置。安裝和第一次啟動照官方的[快速入門](https://code.claude.com/docs/en/quickstart)做。

## 一、CLAUDE.md：放在哪、寫什麼

### 放在哪

CLAUDE.md 依位置分四層[1]：

| 範圍 | 位置 | 放什麼 |
|---|---|---|
| 組織 | 由公司的資訊部門部署 | 整個組織的規範 |
| 使用者 | `~/.claude/CLAUDE.md`（家目錄底下） | 你在每個專案都適用的偏好 |
| 專案 | `./CLAUDE.md` 或 `./.claude/CLAUDE.md` | 團隊共用的事實與規矩，跟著專案 commit |
| 本機專案 | `./CLAUDE.local.md` | 只給自己看的內容，加進 `.gitignore` |

啟動時，Claude Code 把找到的每一份接在一起讀，不會用一份蓋掉另一份[1]。所以兩份寫的規則互相矛盾時，Claude 可能隨便挑一條照做，要自己讓它們一致。子資料夾裡的 CLAUDE.md 啟動時不讀，Claude 處理到那個資料夾的檔案時才載入。

### 寫什麼

寫之前先問兩個問題，Claude 讀專案裡的檔案找得到嗎？它會主動去找嗎？兩個都是「會」，就不用寫[2]。

| 該放 | 不該放 |
|---|---|
| 怎麼驗證做對了，例如測試或檢查的指令 | 讀檔案就看得出來的結構和慣例 |
| 容易誤會的地方，例如看起來沒用、其實還在用的資料夾 | 一步一步的操作流程（改寫成 [SKILL](extensions.md)） |
| 檔案裡看不出來的決定，例如開會說好的做法 | 常常變動的資訊 |
| 你已經糾正過兩次的事 | 長篇的說明和教學 |

官方建議每份控制在 200 行以內，越長越佔上下文，Claude 也越不容易照做[1]。不想從零開始，可以在專案裡打 `/init`，讓 Claude 讀過專案後產生一份初稿，再照上面兩個問題刪。

### 怎麼寫

- **寫到可以驗證。** 寫「縮排用 2 個空格」，不要寫「格式要整齊」；寫「commit 前先跑 `npm test`」，不要寫「記得測試」。
- **用標題和條列分組。** 整理過的內容比一大段文字好照著做。
- **一直加「重要」沒有用。** Claude 老是跳過某一行，通常是檔案太長讓它被淹沒，或這條規則根本不能有例外。前者把檔案刪短，後者改用下一段的做法[2]。
- **定期回頭刪。** 出問題時看是哪一條沒寫清楚，不再需要的就拿掉。

### 指示是請求，不是強制

CLAUDE.md 是給 Claude 讀的說明，它大多會照做，但每一次要不要照做仍由它判斷[2]。「不准改 `.env`」這種一定要擋下的動作，寫在 CLAUDE.md 不夠，要用權限規則或 hook（固定時間點自動執行的檢查，見[擴充機制頁的 Hooks 一節](extensions.md#hooks機制強制不是文字提醒)）。

權限規則分三種，允許（allow）、先問（ask）、禁止（deny）。Claude Code 永遠先看禁止，再看先問，最後才看允許，所以寫了一條範圍很大的禁止規則，就沒辦法再用一條允許規則開例外[3]。

### 專案裡已經有 AGENTS.md

`AGENTS.md` 是 Codex 等其他代理工具讀的說明檔。預設只有工作資料夾和它的上層都沒有 `CLAUDE.md`、`.claude/CLAUDE.md`、`CLAUDE.local.md` 時，Claude Code 才會改讀 `AGENTS.md`，這個行為可以在 `/config` 的 Project instructions 改[1]。兩種工具都用的話，內容寫在 `AGENTS.md`，再建一份 `CLAUDE.md`，第一行寫 `@AGENTS.md` 把它匯入，只給 Claude 看的指示寫在下面。

常見的意外是專案一直靠 `AGENTS.md`，後來加了一份 `CLAUDE.local.md` 放個人偏好，Claude 就不再讀 `AGENTS.md` 了。遇到這種情況，在 `CLAUDE.local.md` 裡寫 `@AGENTS.md` 匯入就好。

## 二、Claude 沒照 CLAUDE.md 做時怎麼查

1. **先確認有沒有載入。** 在對話裡跑 `/context all`，看 Memory files 底下有沒有列出你的檔案，沒列出來的 Claude 就看不到[1]。
2. **有載入，就看寫法。** 指示模糊到有好幾種解讀、兩份檔案講法不同、檔案太長，都會讓它比較不照做[4]。
3. **沒有載入，看位置。** 檔案放在子資料夾時，要等 Claude 處理那裡的檔案才會載入。派出去的 subagent 也要留意，內建負責搜尋和規劃的兩種不讀 CLAUDE.md，重要的限制要直接寫進交辦的內容[4]。

對話拉長、被自動壓縮成摘要之後，又忽然不照做，多半是那條指示沒有留下來[5]：

| 指示寫在哪裡 | 壓縮之後 |
|---|---|
| 專案根目錄的 CLAUDE.md | 重新載入，還在 |
| 子資料夾的 CLAUDE.md | 要等 Claude 再處理那個資料夾的檔案才載入 |
| 只在對話裡講過 | 變成摘要的一部分，細節可能不見 |

要一直有效的規則，寫進專案根目錄的 CLAUDE.md。

## 三、其他設定看官方文件

| 想做的事 | 官方文件 |
|---|---|
| 設定檔有哪幾層、哪一層優先 | [Settings](https://code.claude.com/docs/en/settings) |
| 寫允許、先問、禁止的規則 | [Permissions](https://code.claude.com/docs/en/permissions) |
| 選 Claude 動手前要不要先問你 | [Permission modes](https://code.claude.com/docs/en/permission-modes) |
| 只對某些檔案生效的規則、Claude 自己記的筆記（auto memory） | [Memory](https://code.claude.com/docs/en/memory) |
| 設定沒生效時逐項排查 | [Debug your configuration](https://code.claude.com/docs/en/debug-your-config) |
| 看上下文裡裝了什麼、佔多少 | [Context window](https://code.claude.com/docs/en/context-window) |

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| [1] | How Claude remembers your project | <https://code.claude.com/docs/en/memory> |
| [2] | Best practices for Claude Code | <https://code.claude.com/docs/en/best-practices> |
| [3] | Configure permissions | <https://code.claude.com/docs/en/permissions> |
| [4] | Debug your configuration | <https://code.claude.com/docs/en/debug-your-config> |
| [5] | Explore the context window | <https://code.claude.com/docs/en/context-window> |

延伸：[AI Agent 怎麼運作](agent-basics.md)｜[SKILL、Plugin、MCP 與 Subagent](extensions.md)｜[跨 session 接力：session_log](session-handoff.md)
