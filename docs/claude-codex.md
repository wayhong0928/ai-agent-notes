# Claude Code + Codex 協作

> 查證日期：2026-12-24。

Claude Code 和 Codex 是兩家公司的程式代理工具，可以裝在同一台電腦上互相配合。這頁講為什麼要讓它們分工、怎麼分，以及實際用過之後踩到的坑。

## 一、為什麼要讓兩個 agent 分工

同一個模型自己審查自己寫的東西，很容易帶著「我當初是這樣想的」去護航；就算換一次對話重跑，同一個模型在相近提示詞下產生的意見也容易往同一個方向靠攏，稱不上獨立的第二意見。換一個不同公司、不同模型的 agent 來審查或交叉查證，才是比較站得住腳的獨立視角。分工還有另一個現實理由，把研究、審查、實作拆給不同工具做，省下自己一個個手動比對的時間。

## 二、兩種接法

在 Claude Code 裡叫 Codex 做事，有兩種接法，都要先在本機裝好 Codex CLI（終端機版的 Codex）並登入：

- **裝 plugin**：OpenAI 發布的 [codex-plugin-cc](https://github.com/openai/codex-plugin-cc) 讓你在 Claude Code 裡用 `/codex:review` 這類指令請 Codex 審查或接手任務。安裝步驟和指令清單以它的 README 為準。
- **直接呼叫 `codex exec`**：不裝 plugin，請 Claude 在終端機執行這個指令，把一段任務交給 Codex 跑完再收結果。用法見[官方的非互動模式說明](https://learn.chatgpt.com/docs/non-interactive-mode)。

用 `codex exec` 要先知道三個預設。它預設是唯讀，Codex 說它改不了檔案時，先看這次有沒有加 `-s workspace-write`（允許它改工作資料夾裡的檔案）；它也只在 Git 專案裡執行，其他資料夾要加 `--skip-git-repo-check`[1]。它上網搜尋時，預設查的是 OpenAI 事先存好的索引。要查即時的網頁，在 `~/.codex/config.toml` 最上面加一行 `web_search = "live"`[5]。互動模式用的 `--search` 在 `codex exec` 沒有作用（整理者在 codex-cli 0.179.0 測過）。

## 三、分工模式

**Claude 規劃、Codex 執行**：先讓 Claude Code 把規格拆成可逐條驗證的條件，再把規格連同驗收條件交給 Codex 執行。適合規格已經明確、不需要理解特定專案脈絡的程式或腳本任務，例如「把這支腳本的輸出格式從 CSV 改成 JSON，欄位對照見附表」。

**一方寫、另一方審**：做的人不驗自己的活。Claude Code 寫完一段實作後，讓 Codex 只看改動和驗收條件來審查。適合任何要對外交付的變更，尤其是動到登入驗證、資料寫入、金流這類高風險區塊。

**交叉查證**：同一個事實問題，讓 Claude 跟 Codex 各自查一次官方文件再比對答案。適合「某個 API 旗標存不存在」這類容易被訓練記憶誤導的問題。兩邊查到同一個答案才比較有把握，答案分歧就是該進一步查證的訊號。

## 四、已知的坑

### 背景任務的狀態不能當真

用 plugin 的背景模式派出去的任務，`/codex:status` 顯示的狀態可能跟 Codex 實際進度對不上。plugin 的 issue 裡有人回報過任務存在卻說找不到（[#639](https://github.com/openai/codex-plugin-cc/issues/639)），也有背景程式已經掛掉、狀態卻一直顯示執行中（[#704](https://github.com/openai/codex-plugin-cc/issues/704)）。沒有用背景模式也可能遇到，因為 Claude Code 執行指令超過時限會自動轉到背景，這時它回報的「已轉交」很容易被看成「已做完」。

判斷有沒有做完，要直接檢查預期的輸出檔案在不在、內容對不對、更新時間合不合理。短任務就用前景模式跑。

### 不要讓 Codex 在沙箱裡自己 `git init`

這是在 Windows 上實際遇到的狀況。讓 Codex 在 `workspace-write` 沙箱裡執行 `git init`，建出來的 `.git` 資料夾擁有者可能是沙箱帳號，之後你在沙箱外執行 git 指令，全部會因為「dubious ownership」（資料夾擁有者不是你）而失敗。Git 的初始化由你自己做，或交給沙箱外的 Claude Code 做。

### Codex 預設不讀 CLAUDE.md

Claude Code 讀 `CLAUDE.md`，Codex 讀 `AGENTS.md`。想維護一份就好，有兩種做法：

- 內容寫在 `AGENTS.md`，在旁邊的 `CLAUDE.md` 寫一行 `@AGENTS.md` 把它匯入[2]。
- 內容寫在 `CLAUDE.md`，在 Codex 的 `~/.codex/config.toml` 把它加進 `project_doc_fallback_filenames`。Codex 每個資料夾只讀一份，那個資料夾已經有 `AGENTS.md` 的話，`CLAUDE.md` 就不會被讀到[3]。

兩種都沒設定時，Codex 需要知道的專案脈絡（架構、紅線、命名慣例）要寫進當次的 prompt。Claude Code 自己什麼時候會讀 `AGENTS.md`，見 [Claude Code 設定總覽](official-config.md)第一節。

### 舊教學的 `codex mcp-server` 已經移除

網路上還找得到用 `codex mcp-server` 把 Codex 接進其他工具的教學，這個指令已經被 OpenAI 移除，照抄會失敗[4]。

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| [1] | Codex 非互動模式（預設唯讀、需要 Git 專案） | <https://learn.chatgpt.com/docs/non-interactive-mode> |
| [2] | How Claude remembers your project（`@AGENTS.md` 匯入） | <https://code.claude.com/docs/en/memory> |
| [3] | Codex AGENTS.md（讀取順序、`project_doc_fallback_filenames`） | <https://learn.chatgpt.com/docs/agent-configuration/agents-md> |
| [4] | Codex MCP server removal | <https://learn.chatgpt.com/docs/mcp-server> |
| [5] | Codex web search（預設用快取、改成即時搜尋） | <https://learn.chatgpt.com/docs/web-search> |

延伸：[Claude Code 設定總覽](official-config.md)｜[把 AI 代理的工作環境設計得可靠](harness.md)
