# SKILL、Plugin、MCP 與 Subagent

> 查證日期：2026-12-24。

看懂[代理迴圈](agent-basics.md)之後，下一個常見的卡點是 SKILL、Plugin、MCP、Subagent、Hooks 這幾個詞經常混著用，但它們解決的問題完全不同。這頁先用一張表對照六種擴充機制，再逐一講用途跟常見誤用，最後給一份「該用哪一種」的決策清單。設定範例以 Claude Code 為準，Codex 也有對應的六種機制，放的位置和寫法不同。

## 一、六種機制各解決什麼問題

| 機制 | 解決什麼 | 什麼時候載入 | 放在哪（Claude Code） |
|---|---|---|---|
| CLAUDE.md／AGENTS.md | 讓代理每次啟動都知道專案的事實與規矩，不用每次重講 | 啟動時整份載入，全程留著 | 專案根目錄，或 `~/.claude/` |
| SKILL | 把會重複用到的程序、檢查清單變成隨需載入的知識 | 判斷相關，或你手動叫用時 | `.claude/skills/<name>/SKILL.md` |
| MCP | 讓代理連上外部工具與資料，例如文獻庫、資料庫、雲端硬碟 | 要用某個工具時才載入細節 | `.mcp.json`，或 `~/.claude.json` |
| Subagent | 把一件事交給另一個獨立的對話去做，只收回摘要 | 委派時另開一份上下文 | `.claude/agents/` |
| Plugin | 把上面幾種打包，方便安裝和分享 | 安裝後在啟動時載入元件 | 自己的資料夾，內含 `.claude-plugin/plugin.json` |
| Hooks | 在固定時間點一定會執行的檢查或動作 | 事件發生時 | `.claude/settings.json` |

<figure class="diagram">
<svg class="dg-wide" viewBox="0 0 700 312" role="img" aria-labelledby="dgex-w">
<title id="dgex-w">Claude Code 裡六種機制生效的時間點。啟動時：CLAUDE.md 整份載入並全程留在上下文，Plugin 在啟動時載入其中的元件。用到時才載入：SKILL 在判斷相關或手動叫用時載入完整內容，MCP 要用某個工具時才載入細節，Subagent 在委派時另開獨立上下文。事件觸發時：Hooks 在編輯檔案前、session 結束時這類事件發生時自動執行。</title>
<rect class="dg-you" x="10" y="10" width="216" height="40" rx="10"/>
<text class="dg-t" x="118" y="36" text-anchor="middle">啟動時</text>
<rect class="dg-key" x="242" y="10" width="216" height="40" rx="10"/>
<text class="dg-t" x="350" y="36" text-anchor="middle">用到時才載入</text>
<rect class="dg-you" x="474" y="10" width="216" height="40" rx="10"/>
<text class="dg-t" x="582" y="36" text-anchor="middle">事件觸發時</text>
<rect class="dg-box" x="10" y="66" width="216" height="70" rx="10"/>
<text class="dg-c" x="26" y="92">CLAUDE.md</text>
<text class="dg-s" x="26" y="116">整份載入，全程留在上下文</text>
<rect class="dg-box" x="10" y="148" width="216" height="70" rx="10"/>
<text class="dg-c" x="26" y="174">Plugin</text>
<text class="dg-s" x="26" y="198">安裝後在啟動時載入元件</text>
<rect class="dg-box" x="242" y="66" width="216" height="70" rx="10"/>
<text class="dg-c" x="258" y="92">SKILL</text>
<text class="dg-s" x="258" y="116">判斷相關或手動叫用時載入</text>
<rect class="dg-box" x="242" y="148" width="216" height="70" rx="10"/>
<text class="dg-c" x="258" y="174">MCP</text>
<text class="dg-s" x="258" y="198">要用某個工具才載入細節</text>
<rect class="dg-box" x="242" y="230" width="216" height="70" rx="10"/>
<text class="dg-c" x="258" y="256">Subagent</text>
<text class="dg-s" x="258" y="280">委派時另開獨立上下文</text>
<rect class="dg-box" x="474" y="66" width="216" height="70" rx="10"/>
<text class="dg-c" x="490" y="92">Hooks</text>
<text class="dg-s" x="490" y="112">編輯檔案前、session 結束時</text>
<text class="dg-s" x="490" y="128">這類事件發生就自動執行</text>
</svg>
<svg class="dg-narrow" viewBox="0 0 350 560" role="img" aria-labelledby="dgex-n">
<title id="dgex-n">Claude Code 裡六種機制生效的時間點。啟動時：CLAUDE.md 整份載入並全程留在上下文，Plugin 在啟動時載入其中的元件。用到時才載入：SKILL 在判斷相關或手動叫用時載入完整內容，MCP 要用某個工具時才載入細節，Subagent 在委派時另開獨立上下文。事件觸發時：Hooks 在編輯檔案前、session 結束時這類事件發生時自動執行。</title>
<rect class="dg-you" x="25" y="10" width="300" height="36" rx="10"/>
<text class="dg-t" x="175" y="34" text-anchor="middle">啟動時</text>
<rect class="dg-box" x="25" y="56" width="300" height="56" rx="10"/>
<text class="dg-c" x="41" y="78">CLAUDE.md</text>
<text class="dg-s" x="41" y="100">整份載入，全程留在上下文</text>
<rect class="dg-box" x="25" y="120" width="300" height="56" rx="10"/>
<text class="dg-c" x="41" y="142">Plugin</text>
<text class="dg-s" x="41" y="164">安裝後在啟動時載入元件</text>
<rect class="dg-key" x="25" y="192" width="300" height="36" rx="10"/>
<text class="dg-t" x="175" y="216" text-anchor="middle">用到時才載入</text>
<rect class="dg-box" x="25" y="238" width="300" height="56" rx="10"/>
<text class="dg-c" x="41" y="260">SKILL</text>
<text class="dg-s" x="41" y="282">判斷相關或手動叫用時載入</text>
<rect class="dg-box" x="25" y="302" width="300" height="56" rx="10"/>
<text class="dg-c" x="41" y="324">MCP</text>
<text class="dg-s" x="41" y="346">要用某個工具才載入細節</text>
<rect class="dg-box" x="25" y="366" width="300" height="56" rx="10"/>
<text class="dg-c" x="41" y="388">Subagent</text>
<text class="dg-s" x="41" y="410">委派時另開獨立上下文</text>
<rect class="dg-you" x="25" y="438" width="300" height="36" rx="10"/>
<text class="dg-t" x="175" y="462" text-anchor="middle">事件觸發時</text>
<rect class="dg-box" x="25" y="484" width="300" height="66" rx="10"/>
<text class="dg-c" x="41" y="506">Hooks</text>
<text class="dg-s" x="41" y="526">編輯檔案前、session 結束時</text>
<text class="dg-s" x="41" y="542">這類事件發生就自動執行</text>
</svg>
<figcaption>Claude Code 裡六種機制生效的時間點，依上表整理。</figcaption>
</figure>

## 二、每種機制的用途與常見誤用

### CLAUDE.md／AGENTS.md：專案事實與紅線

這份說明檔放事實，例如哪個資料夾放原始資料、哪些檔案禁止修改。某一段變成一套步驟，就該搬進 SKILL。

**常見誤用**：把代理讀程式碼就能推得出的東西也寫進去。檔案越長，重要的規則越容易被忽略。怎麼取捨見 [Claude Code 設定總覽](official-config.md)。

### SKILL：隨需載入的程序

一個 SKILL 就是一個資料夾裡的 `SKILL.md`，開頭用 `---` 圍起來的設定必須從檔案第一行開始：

```yaml
---
name: check-broken-links
description: 掃描專案裡所有 Markdown 連結，找出指向不存在檔案的失效連結。
  當使用者要求「檢查連結」「找失效連結」時使用。
---

對指定的目錄執行以下步驟：
1. 搜尋所有 .md 檔案裡的連結語法
2. 逐一比對連結目標是否存在
3. 輸出表格：檔名、行號、連結文字、目標路徑、是否存在
```

平常只有 `description` 會被代理看到，它靠這段文字判斷要不要用這個 SKILL，叫用時才載入全文。你也可以打 `/check-broken-links` 直接叫用[1]。

**常見誤用**：`description` 寫得太籠統（例如只寫「檢查文件」），代理判斷不出什麼時候該用；或者把整份參考資料塞進 `SKILL.md`。官方建議本體控制在 500 行以內，細節另外放進別的檔案，用連結引用[1]。

**用別人的 SKILL 前先看 `allowed-tools`**：這個欄位列出的工具，叫用時不用問過你就能用。就算在你從沒信任過的資料夾裡用非互動模式（`claude -p`）執行，專案 SKILL 的 `allowed-tools` 照樣生效，所以在別人的 repo 跑 Claude Code 之前，先看過這一欄[1]。

### MCP：接上外部工具

MCP（Model Context Protocol）是一套讓代理接上外部工具的共通規格。專案要用的 MCP server 寫在根目錄的 `.mcp.json`，跟著版本控制走，團隊每個人就接到同一組工具。

**常見誤用**：以為裝了 MCP 就不會有幻覺答案。MCP 只解決「有沒有真的東西可以查」，代理仍然可能查了卻答錯，或選錯要查的工具。接上文獻庫之後，還是要核對它引用的內容真的出自查到的資料。

本機與遠端怎麼分、scope 怎麼選、安裝前看什麼，見 [MCP 入門與實戰](mcp.md)。

### Subagent：獨立乾淨的視角

Subagent 是主對話派出去做事的另一個代理，有自己的上下文，做完只把結果帶回來。適合三種情況：任務會產生大量你不需要留在主線的內容（搜尋結果、檔案全文）、想替某個任務限制工具權限、工作自成一體，可以只回傳摘要[2]。

**常見誤用**：拿它處理需要頻繁來回微調的任務。Subagent 預設從零開始，看不到主對話講過的事，這種情況留在主對話做比較快[2]。

定義檔怎麼寫、有哪些欄位，見 [Claude Code 的 subagent 文件](https://code.claude.com/docs/en/sub-agents)。

### Plugin：打包分享

`plugin.json` 只有 `name` 是必填。容易踩的坑是資料夾配置，只有 `plugin.json` 放在 `.claude-plugin/` 裡，`skills/`、`agents/`、`hooks/` 都要放在 plugin 根目錄[3]。把 SKILL 包成 plugin 發布的完整過程，見[把教材做成 SKILL](skill-build.md)。

Plugin 裡還能放 mod，用程式碼改 Claude Code 的介面與行為，例如在對話旁邊加一個面板。mod 用你的權限執行，不在沙箱裡，只裝信任來源的，見[官方的 mods 說明](https://code.claude.com/docs/en/plugins/mods/overview)。

### Hooks：機制強制，不是文字提醒

寫在 CLAUDE.md 的規則是給代理讀的，它大多會照做，但每一次要不要照做仍由它決定。Hooks 由 Claude Code 自己執行，不經過模型判斷，所以真正不能妥協的規矩要放在這裡[4]。

例如擋掉對敏感檔案的編輯，做法是掛在 `PreToolUse` 事件（工具執行之前）上，用一支腳本判斷路徑，命中就用 `exit 2` 結束。

有三件事要先知道，否則會以為有擋其實沒擋[5]：

- **用 `exit 2` 來擋**。腳本用 `exit 1` 或其他數字結束，多數事件會當成 hook 自己出錯，動作照常進行。
- **hook 壞掉時預設放行**。路徑打錯、腳本當掉、逾時，多數事件的動作會照樣執行。要讓它壞掉時也擋下來，在那個 hook 加上 `"onFailure": "block"`，Claude Code 要 2.1.295 以上才有這個設定；加在 `Stop` 或背景執行（`async`）的 hook 上沒有作用。沒裝 Git Bash 的 Windows 是例外，`PreToolUse` 的 hook 壞掉時反而可能把動作擋下來。
- **Windows 上別直接啟動 `.sh`**。設定裡有 `args` 欄位時，Claude Code 會跳過 shell 直接啟動程式，在 Windows 上只啟動得了 `.exe` 這類真正的執行檔。

所以裝好之後，故意做一次該被擋的動作，看它有沒有真的擋下來，再留意畫面上有沒有 `hook failed` 的提示。完整的事件與欄位見[官方 hooks 指南](https://code.claude.com/docs/en/hooks-guide)。

**常見誤用**：把該用 Hooks 卡住的規矩，寫成 CLAUDE.md 裡的一句「請不要修改 xxx」。

## 三、該用哪一種：決策清單

依序問自己這幾個問題：

1. **這是一條事實還是一套程序？** 事實（這個專案是什麼、有什麼紅線）→ CLAUDE.md／AGENTS.md。程序（一套會重複執行的檢查或步驟）→ SKILL。
2. **需要接觸目前工具箱之外的東西嗎？**（例如查公司內部資料庫、讀 Google Drive 裡的檔案）需要 → MCP。
3. **這個任務會製造大量你不需要看到的雜訊，或者需要獨立不受污染的視角嗎？** 是 → Subagent。
4. **這件事必須每次都發生，不能靠模型自己記得嗎？** 是 → Hooks。
5. **上面幾樣東西累積到值得跨專案重複使用，或想分享給別人嗎？** 是 → 打包成 Plugin。

不確定的時候，先從最輕的做起：一條規則先寫進 CLAUDE.md，發現自己在重複貼同一段指示三次以上，才升級成 SKILL；SKILL 累積到五個以上、且想分享時，才打包成 Plugin。

CLAUDE.md 怎麼寫，見 [Claude Code 設定總覽](official-config.md)。這些機制怎麼合起來讓產出可靠，見[把 AI 代理的工作環境設計得可靠](harness.md)。

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| [1] | Extend Claude with skills | <https://code.claude.com/docs/en/skills> |
| [2] | Create custom subagents | <https://code.claude.com/docs/en/sub-agents> |
| [3] | Plugin manifest reference | <https://code.claude.com/docs/en/plugins/manifest-reference> |
| [4] | Best practices for Claude Code | <https://code.claude.com/docs/en/best-practices> |
| [5] | Hooks reference | <https://code.claude.com/docs/en/hooks> |

延伸：[AI Agent 怎麼運作](agent-basics.md)｜[把 AI 代理的工作環境設計得可靠](harness.md)
