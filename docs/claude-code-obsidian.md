# Claude Code 接上 Obsidian vault

> 查證日期：2026-12-24。

Obsidian 的 vault 就是你電腦上的一個資料夾，裡面是一堆 Markdown 檔案，加上一個 `.obsidian` 設定目錄 [B1]。Claude Code 本來就會直接讀寫本機檔案，所以大部分情況不需要裝外掛，把 vault 資料夾交給它就能用。

這頁先講零安裝的路徑 A，再講改名、搬檔這類只有 Obsidian 自己做得好的事怎麼補（路徑 B）。

## 路徑 A：把 vault 當成工作目錄（零安裝，先做這個）

**做法一：直接進 vault 開工**，適合這次就是要整理筆記。

```bash
cd /path/to/YourVault
claude
```

**做法二：留在原本的專案，另外授權 vault**，適合一邊寫程式一邊記筆記。

```bash
claude --add-dir /path/to/YourVault
```

兩種做法差在 `CLAUDE.md` 會不會被讀到。想在 vault 裡放一份 `CLAUDE.md` 規定筆記怎麼寫、有哪些欄位，用做法一最省事，因為 vault 就是主工作目錄。做法二加進來的目錄，`CLAUDE.md` 預設不會載入，要另外設環境變數 `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1` [A1]。

vault 放在 NAS 這類網路磁碟上，`\\server\share` 形式的路徑加不進來，Windows 上要先對應成磁碟機代號 [A2]。

### 最小測試：確認真的串上了

挑一篇有 frontmatter（筆記最上方用 `---` 包起來的欄位）的筆記，對 Claude Code 說：

```
讀 /path/to/YourVault/某篇筆記.md，只回報它 frontmatter（--- 之間的 YAML）裡有哪些欄位跟值，不要改任何東西。
```

- **回報得出欄位名稱**：路徑與讀取權限都正確，串接成功。
- **說找不到檔案或沒有權限**：路徑打錯，或用了做法二但路徑沒對上，留意 Windows 反斜線與空白字元。
- **回報的欄位跟你在 Obsidian 裡看到的對不上**：讀到的可能是另一個同名檔案，用完整路徑再試一次。

### 用這條路要注意的事

以下除了標注來源的，都是整理者的操作建議。

- **先備份或先 commit。** vault 是 Git 專案的話，隨時能用 `git diff` 看 Claude 改了什麼，也隨時能還原。這是整頁最划算的一個習慣。
- **`.obsidian/` 不要讓 Claude 亂動。** 這個資料夾放 vault 的 Obsidian 設定，改壞了，外掛設定、主題、版面會一起出事。用做法一時，在 vault 的 `.claude/settings.json` 加一條權限規則，讓 Claude 的編輯工具改不了這個資料夾。它跑的 Python 這類腳本自己開檔來改，這條規則擋不住 [A2]。規則開頭的 `/` 代表 vault 這一層，所以要寫在 vault 裡的這份設定檔，寫進 `~/.claude/settings.json` 會對到別的位置 [A2]。

    ```json
    {
      "permissions": {
        "deny": ["Edit(/.obsidian/**)"]
      }
    }
    ```

- **Obsidian 正開著同一篇筆記時，先關掉分頁。** 編輯器裡是 Obsidian 記住的版本，Claude Code 從檔案那一端改，兩邊可能互相蓋掉。
- **改檔名、搬檔案不要用 `mv`。** 純檔案系統的移動不會更新別篇筆記裡指向它的連結。要搬要改名，用下面的路徑 B，或回 Obsidian 介面操作。
- **連結格式先講好。** Obsidian 認得 `[[筆記名]]` 和 `[文字](路徑.md)` 兩種寫法，效果一樣 [B2]。vault 習慣用哪一種，寫進 `CLAUDE.md`，免得混著用。frontmatter 裡的 `[[筆記名]]` 要用引號包起來 [B3]。
- **有開 Obsidian Sync 的話，大量修改前先改衝突設定。** 同一檔案在兩台裝置各自改過就會衝突，Markdown 檔預設自動合併，也可以改成建立衝突檔案讓你自己決定，這個設定每台裝置各設一次 [B4]。先切成建立衝突檔案，比事後從合併結果裡撿回重複段落輕鬆。

## 路徑 B：補上 Obsidian 官方 CLI（處理「Obsidian 才知道的事」）

路徑 A 的盲點是 Claude Code 看到的是檔案，不知道 Obsidian 的規則。改名不會更新別篇筆記裡的連結，也不知道今天的日記該建在哪。

Obsidian 官方有一套命令列工具（CLI，在終端機打指令操作的程式），開日記、搜尋、改名、搬檔都能做，用的時候 Obsidian 要開著 [B5]。

啟用步驟 [B5]：

1. 打開 Settings → General。
2. 開啟 **Command line interface**。
3. 依提示完成註冊。

之後 Claude Code 就能在終端機呼叫它。先讓它跑一次，看有哪些指令：

```bash
obsidian help
```

用 `obsidian move`、`obsidian rename` 搬檔和改名，vault 開著「自動更新內部連結」這個設定時，別篇筆記裡的連結會一起改好 [B5]。把「改名、搬檔案一律走 `obsidian` CLI，不要用 `mv`」寫進 vault 的 `CLAUDE.md`，就能避開路徑 A 最常見的斷連結。

## 其他接法

Obsidian 的社群外掛裡，有的讓 Claude Code 透過 MCP（接外部工具的共通規格）操作 vault，有的把代理直接嵌進 Obsidian 視窗。要找的話到 [Obsidian 的外掛目錄](https://community.obsidian.md/plugins)搜尋 Claude，裝之前先看 [MCP 入門與實戰](mcp.md)的安裝前檢查。

這類外掛多半會給你一組 API key，拿到它的人就能讀寫你整個 vault。用 `claude mcp add` 加入時指定 `--scope user`，不要把 key 寫進會跟著專案 commit 出去的 `.mcp.json`。

加完之後連不上，先查憑證。以常見的 [Local REST API](https://github.com/coddingtonbear/obsidian-local-rest-api) 外掛來說，它用自己產生的憑證走 HTTPS，電腦還沒信任這張憑證就可能連不上，照它 README 的說明處理。

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| A1 | How Claude remembers your project（`--add-dir` 目錄的 CLAUDE.md） | <https://code.claude.com/docs/en/memory> |
| A2 | Configure permissions（路徑規則、網路路徑） | <https://code.claude.com/docs/en/permissions> |
| B1 | Obsidian：Manage vaults | <https://obsidian.md/help/manage-vaults> |
| B2 | Obsidian：Internal links | <https://obsidian.md/help/links> |
| B3 | Obsidian：Properties | <https://obsidian.md/help/properties> |
| B4 | Obsidian：Troubleshoot Obsidian Sync | <https://obsidian.md/help/sync/troubleshoot> |
| B5 | Obsidian CLI | <https://obsidian.md/help/cli> |

延伸：[Claude Code 設定總覽](official-config.md)｜[MCP 入門與實戰](mcp.md)
