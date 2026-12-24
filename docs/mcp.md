# MCP 入門與實戰

> 查證日期：2026-12-24。

[SKILL、Plugin、MCP 與 Subagent](extensions.md#mcp接上外部工具)把 MCP 跟其他擴充機制放在一起比較過。這頁只講 MCP，包括它是什麼、設定存在哪裡、安裝前要看什麼，以及 Windows 上會踩到的坑。安裝指令和登入步驟照官方的 [MCP 快速入門](https://code.claude.com/docs/en/mcp-quickstart)做。

## 1. MCP 是什麼

MCP（Model Context Protocol）是一套把 AI 應用程式接上外部系統的開放標準。官方把它比喻成 AI 應用程式的 USB-C 埠，工具照這個規格做一次，支援 MCP 的程式都能接[1]。提供工具的那一端叫 MCP server，它可以對外提供三種東西：

- **tools**：可以執行的動作，例如搜尋文獻
- **resources**：可以讀取的資料
- **prompts**：預先設計好的提示樣板

MCP 規格定了兩種標準的連線方式[2]，Claude Code 都支援：

| 連線方式 | server 在哪裡 | 適合 |
|---|---|---|
| stdio | 你自己的電腦上，由 Claude Code 啟動一個程式 | 要用到本機檔案或瀏覽器的工具 |
| Streamable HTTP | 遠端，對方給你一個網址 | 雲端服務，本機不用裝東西 |

舊教學會看到第三種叫 SSE，官方已經列為棄用，能選 HTTP 就選 HTTP[3]。對方給的網址是 `wss://` 開頭的話，那是 WebSocket，要寫進 `.mcp.json` 或用 `claude mcp add-json` 加入[3]。

<figure class="diagram">
<svg class="dg-wide" viewBox="0 0 700 260" role="img" aria-labelledby="dgmc-w">
<title id="dgmc-w">MCP 規格現行的兩種標準 transport，以 Claude Code 當 client 為例。stdio 是啟動一個本機子行程，透過標準輸入輸出傳 JSON-RPC 訊息；Streamable HTTP 是對遠端伺服器的單一 endpoint 發 HTTP POST，回覆是 JSON 或 SSE 串流。兩種 server 都對外提供 tools、resources、prompts 三種原語。</title>
<defs><marker id="dgmc-hw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="dg-key" x="10" y="20" width="150" height="220" rx="12"/>
<text class="dg-t" x="85" y="136" text-anchor="middle">Claude Code</text>
<rect class="dg-box" x="430" y="20" width="260" height="100" rx="12"/>
<text class="dg-t" x="560" y="50" text-anchor="middle">本機 MCP server</text>
<text class="dg-s" x="560" y="74" text-anchor="middle">由 client 啟動的子行程</text>
<text class="dg-c" x="560" y="100" text-anchor="middle">tools · resources · prompts</text>
<rect class="dg-box" x="430" y="140" width="260" height="100" rx="12"/>
<text class="dg-t" x="560" y="170" text-anchor="middle">遠端 MCP server</text>
<text class="dg-s" x="560" y="194" text-anchor="middle">對外開一個 MCP endpoint</text>
<text class="dg-c" x="560" y="220" text-anchor="middle">tools · resources · prompts</text>
<path class="dg-line" d="M162,70 L428,70" marker-start="url(#dgmc-hw)" marker-end="url(#dgmc-hw)"/>
<text class="dg-c" x="295" y="58" text-anchor="middle">stdio</text>
<text class="dg-l" x="295" y="90" text-anchor="middle">標準輸入輸出上的 JSON-RPC 訊息</text>
<path class="dg-line" d="M162,190 L428,190" marker-start="url(#dgmc-hw)" marker-end="url(#dgmc-hw)"/>
<text class="dg-c" x="295" y="178" text-anchor="middle">Streamable HTTP</text>
<text class="dg-l" x="295" y="210" text-anchor="middle">HTTP POST，回 JSON 或 SSE 串流</text>
</svg>
<svg class="dg-narrow" viewBox="0 0 350 400" role="img" aria-labelledby="dgmc-n">
<title id="dgmc-n">MCP 規格現行的兩種標準 transport，以 Claude Code 當 client 為例。stdio 是啟動一個本機子行程，透過標準輸入輸出傳 JSON-RPC 訊息；Streamable HTTP 是對遠端伺服器的單一 endpoint 發 HTTP POST，回覆是 JSON 或 SSE 串流。兩種 server 都對外提供 tools、resources、prompts 三種原語。</title>
<defs><marker id="dgmc-hn" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<rect class="dg-box" x="25" y="10" width="300" height="96" rx="12"/>
<text class="dg-t" x="175" y="38" text-anchor="middle">本機 MCP server</text>
<text class="dg-s" x="175" y="62" text-anchor="middle">由 client 啟動的子行程</text>
<text class="dg-c" x="175" y="88" text-anchor="middle">tools · resources · prompts</text>
<path class="dg-line" d="M100,170 L100,108" marker-start="url(#dgmc-hn)" marker-end="url(#dgmc-hn)"/>
<text class="dg-c" x="116" y="134">stdio</text>
<text class="dg-l" x="116" y="152">標準輸入輸出上的 JSON-RPC</text>
<rect class="dg-key" x="25" y="172" width="300" height="46" rx="12"/>
<text class="dg-t" x="175" y="201" text-anchor="middle">Claude Code</text>
<path class="dg-line" d="M100,220 L100,282" marker-start="url(#dgmc-hn)" marker-end="url(#dgmc-hn)"/>
<text class="dg-c" x="116" y="246">Streamable HTTP</text>
<text class="dg-l" x="116" y="264">HTTP POST，回 JSON 或 SSE 串流</text>
<rect class="dg-box" x="25" y="284" width="300" height="96" rx="12"/>
<text class="dg-t" x="175" y="312" text-anchor="middle">遠端 MCP server</text>
<text class="dg-s" x="175" y="336" text-anchor="middle">對外開一個 MCP endpoint</text>
<text class="dg-c" x="175" y="362" text-anchor="middle">tools · resources · prompts</text>
</svg>
<figcaption>兩種連線方式，以及 server 對外提供的三種東西[1][2]。</figcaption>
</figure>

!!! tip "MCP 不解決幻覺"
    裝了 MCP，代理還是可能查了卻答錯，或選錯要查的工具。接上文獻庫之後，要核對它引用的內容真的出自查到的資料。

## 2. scope 怎麼選

Scope 決定一台 MCP server 登記在哪個檔案、誰會用到它[3]：

| Scope | 誰用得到 | 存在哪裡 | 什麼時候選 |
|---|---|---|---|
| `local`（預設） | 只有你，只在這個專案 | `~/.claude.json` | 先試用看看 |
| `project` | 拿到這個專案的每個人 | 專案根目錄的 `.mcp.json` | 團隊要用同一組工具 |
| `user` | 只有你，每個專案都能用 | `~/.claude.json` | 自己常用的工具 |

裝完換到別的專案就看不到，通常是因為沒指定 scope，用了預設的 `local`。要每個專案都能用，加入時寫 `--scope user`。

`project` 的設定檔會跟著專案 commit 出去，所以不要把 API key 直接寫進 `.mcp.json`。這個檔案支援 `${變數名稱}` 的寫法，把 key 放在各自電腦的環境變數裡就好[3]。

## 3. 裝好之後確認它真的在運作

出現 `Added` 開頭的訊息，只代表設定寫進去了，不代表連得上。分兩步確認：

1. 在終端機跑 `claude mcp get <名稱>`，看它有沒有連上，沒連上會寫出原因[3]。
2. 進到對話裡，請 Claude 用這個工具查一件事。看輸出裡有沒有出現這台 server 的工具名稱，有才表示答案是查來的，沒有的話 Claude 可能是憑記憶回答。

## 4. 安全：安裝前看什麼

官方的提醒是，連接之前先確認你信任這台 server，會抓取外部內容的 server 可能讓你遇到 prompt injection（藏在網頁或文件裡、想騙代理照做的指令）[3]。Anthropic 會審核上架到官方目錄的 connector（連到雲端服務的現成 server），但不會替任何 MCP server 做安全稽核[4]，所以在官方目錄裡找得到，不等於有人檢查過它的安全。

安裝前逐項看，這份清單是整理者歸納的：

- **誰做的。** 官方建議自己寫，或用你信任的提供者做的 server[4]。同名的仿冒品很多，從該服務的官方網站連過去找。
- **會不會抓外部內容。** 會爬網頁、讀外來文件的 server，prompt injection 的風險比較高。
- **它有哪些工具。** 確定信任來源之後，可以先用官方的 [MCP Inspector](https://github.com/modelcontextprotocol/inspector) 連上去，看它列出哪些工具、呼叫後回什麼。本機的 server 一連上就會在你的電腦上執行，來路不明的不要拿來試。
- **要什麼權限。** 只放行用得到的工具。權限規則寫成 `mcp__<server 名稱>__<工具名稱>` 可以只開一個工具，不用整台都放行[5]。
- **別人的專案帶了什麼。** 打開別人的專案，在對話裡 Claude Code 通常會先問你要不要核准裡面 `.mcp.json` 列的 server，看清楚再同意。用 `claude -p` 這種非互動方式跑就不會問，直接載入[3]，所以陌生的專案先打開 `.mcp.json` 看過，或加上 `--strict-mcp-config`，只載入你用 `--mcp-config` 指定的 server。plugin 和帳號上的 connector 也會帶進 server，只看 `.mcp.json` 看不到全部[4]。

## 5. Windows 踩坑實錄

**裝 server 時不用包 `cmd /c`。** 網路上有些教學會在指令前面加 `cmd /c`，官方教學是直接寫，並說明 `claude mcp add` 在 PowerShell、命令提示字元和其他 shell 裡用法都一樣[6]。例如：

```bash
claude mcp add playwright -- npx -y @playwright/mcp@latest
```

**在 Git Bash 裡照抄 `cmd /c`，會被改成 `C:/`。** Git Bash 會自動把看起來像路徑的 `/c` 轉成 `C:/`，寫進設定檔的指令就壞了，之後一直連線逾時。這個問題有人回報過，後來因為太久沒有回應被自動關閉[7]，整理者在自己的 Windows 電腦上也重現過。最簡單的解法是照上一段，不要包 `cmd /c`。一定要包的話，有兩個做法：

- 改用 PowerShell 跑這條指令。
- 留在 Git Bash 的話，在指令前面加 `MSYS_NO_PATHCONV=1`，關掉自動轉換。

裝完跑一次 `claude mcp get <名稱>`，看 `Args` 那一欄。它列出 Claude Code 實際會執行的參數，出現 `C:/` 就是中了這個坑，不用等到連線逾時才回頭找。`Args` 正確卻還是連不上的話，回報這個問題的人是改用 `node` 直接執行 server 的程式檔才成功[7]，可以試這個做法。

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| [1] | What is the Model Context Protocol? | <https://modelcontextprotocol.io/introduction> |
| [2] | MCP Transports | <https://modelcontextprotocol.io/docs/concepts/transports> |
| [3] | Connect Claude Code to tools via MCP | <https://code.claude.com/docs/en/mcp> |
| [4] | Security（MCP security 一節） | <https://code.claude.com/docs/en/security> |
| [5] | Configure permissions（MCP 工具的規則寫法） | <https://code.claude.com/docs/en/permissions> |
| [6] | Connect to MCP servers（快速入門） | <https://code.claude.com/docs/en/mcp-quickstart> |
| [7] | GitHub Issue #46360：`/c` 被轉成 `C:/` | <https://github.com/anthropics/claude-code/issues/46360> |

延伸：[SKILL、Plugin、MCP 與 Subagent](extensions.md)｜[Claude Code 接上 Obsidian vault](claude-code-obsidian.md)｜[Codex 的 MCP 設定](https://learn.chatgpt.com/docs/extend/mcp)
