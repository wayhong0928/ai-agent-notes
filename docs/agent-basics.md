# AI Agent 怎麼運作

> 查證日期：2026-12-24（第三節）；其餘 2026-10-05。方案與功能變動快，請以官方最新說明為準。

你跟 ChatGPT 或 Claude 網頁版聊天時，發生的事情很單純：你打字、模型回一段文字、結束。這頁要講的是另一種東西，叫「agent」（代理），中文教材常譯「AI 代理」。它跟聊天機器人的差別在於多了工具，跟一個會反覆執行的迴圈。搞懂這個差異，才看得懂後面 SKILL、MCP、Subagent 這些機制到底在解決什麼問題。

## 一、聊天機器人跟 agent，差在哪裡

聊天機器人只做一件事：讀你的訊息，輸出文字。它看不到你的檔案，也不能真的去執行任何動作，你要它「幫我查一下這個檔案有沒有錯字」，它只能憑你貼給它的內容回答，貼多少，它就只看得到多少。

Agent 多了兩個東西：**工具**跟**迴圈**。Claude Code 的官方文件把這句話講得很直接：「沒有工具，Claude 只能用文字回應；有了工具，Claude 可以真的動手：讀你的程式碼、編輯檔案、執行指令、搜尋網路、串接外部服務」[1]。工具讓模型從「只會講」變成「能夠做」；迴圈則讓它一步接一步做下去，而不是回一次就結束。

官方把這個迴圈拆成三個階段：**蒐集脈絡（gather context）、採取行動（take action）、驗證結果（verify results）**。這三個階段會交錯進行，不是死板的三步驟，模型會依照上一步學到的東西，決定下一步該做什麼，一路串起十幾個動作，中途發現方向不對還會自己修正[1]。

### 走一遍實際例子

假設你對一個代理型工具說：「幫我找出這個專案裡所有失效的連結並修好。」它大概會這樣走：

1. **蒐集脈絡**：先搜尋專案裡所有的 Markdown 檔案，抓出裡面每一個連結語法。
2. **蒐集脈絡**：逐一比對每個連結指向的檔案是不是真的存在，列出一份失效連結清單，包含檔名與行號。
3. **採取行動**：對清單裡的第一個失效連結，去找可能是哪個檔案被改名或搬移了。
4. **驗證結果**：確認找到的新路徑是對的（例如檔名對得起來、內容也對得上主題），不是隨便找一個相似名字的檔案套進去。
5. **採取行動**：把連結改成新路徑。
6. 重複第 3 到第 5 步，直到清單跑完。
7. **驗證結果**：重新掃描一次整個專案，確認沒有殘留的失效連結；如果專案有建置流程，順便跑一次建置，看看有沒有因為改連結弄壞別的東西。
8. 遇到「找不到對應的新檔案，也看不出原本連去哪裡」這種情況，它會停下來問你，不會隨便猜一個答案填上去。

這整個過程你只下了一句指令，剩下的步驟都是它自己決定的：要不要先列清單、要不要每改一個就驗一次、遇到不確定的情況要不要問你。聊天機器人做不到這件事，因為它連你的專案資料夾長什麼樣子都看不到。

## 二、上下文視窗：為什麼會滿，滿了會怎樣

**上下文視窗（context window）**是模型這一次能同時看到的所有內容：你的對話紀錄、它讀過的檔案、它跑過的指令輸出、系統指示、已載入的規則檔案，全部加起來的總量[2]。這個視窗是有限的，跟人的記憶力有限是一樣的道理，不是模型「不想記」，是塞不進去。

為什麼會滿？兩個原因加在一起。一是視窗本身有上限，做得越多、讀得越多，累積的內容自然越多；二是模型的注意力機制本身，讓內容越長，模型從中間精準抓出某一句話的能力越弱，官方研究稱這個現象是「context rot」：隨著視窗裡的 token 數增加，模型從中準確回想資訊的能力會下降，而且是漸進式的衰退，不是忽然斷崖式失憶[3]。舉例來說，一場很長的對話裡，你在最前面交代過「不要動 `data/raw/` 資料夾」，這類早期講過的限制條件，到對話後段就可能被模型忽略，不是它故意不聽，是回想的準確度已經隨著內容變長而下降。

滿了之後會發生什麼事？Claude Code 會自動把整段對話濃縮成摘要，代價是舊資訊可能被犧牲：摘要會保留你提過的需求和關鍵程式碼片段，對話早期的詳細指示可能會遺失[2]。這也是為什麼官方建議把「一定要記住的規則」寫進 CLAUDE.md 這類常駐檔案，不要只講一次就指望它記得，對話一旦被摘要壓縮過，早期講的細節本來就有可能保不住[2]。

那「新開一個對話」跟「等它自動壓縮」有什麼不同？壓縮（compaction）是在同一個對話裡，把舊內容摘要濃縮之後繼續用同一個上下文；新開一個對話（Claude Code 裡是新的 session）則是完全重置，帶著全新的上下文視窗，不記得上一個對話的任何細節，除非你自己把重點寫進 CLAUDE.md 或機制上自動累積的記憶檔案裡[2][4]。官方對「一直反覆修正同一個錯誤，卻越改越糟」這種情況的建議，正是新開一個對話重新開始，而不是在已經被錯誤答案汙染過的上下文裡繼續修。這代表新開對話有時候是止血的辦法[4]。

## 三、工具權限與沙箱：為什麼要先問過你

Agent 能真的去改你的檔案、跑你的指令，這正是它最有價值也最危險的地方。兩家主要的代理型工具都有兩層防線可以設，一層是權限，決定動手前要不要先問你；一層是沙箱，在指令跑起來之後，由作業系統限制它碰得到哪些檔案和網路。Claude Code 的沙箱不支援原生 Windows，要在 WSL2（Windows 裡的 Linux 環境）裡用。

各有哪些模式、預設是哪一種，會隨版本改，直接看 [Claude Code 的權限模式](https://code.claude.com/docs/en/permission-modes)[5]與 [Codex 的沙箱說明](https://learn.chatgpt.com/docs/sandboxing)[6]。

### 動手前先 commit：`/rewind` 有些改動退不回去

Claude Code 會在你每次送出要求時留一個復原點（checkpoint），改壞了用 `/rewind` 退回去。它只管 Claude 用檔案編輯工具改的東西，有幾種情況要自己留意[8]：

- **只被 Bash 指令改過的檔案**不追蹤，倒回去之後還是改過的樣子。
- **多數 subagent（Claude 派出去另開視窗做事的分身）改的檔案**退不了，除非 Claude 在你的對話裡已經編輯過同一個檔。
- **符號連結和硬連結的檔案**，還原時會跳過。
- **你自己或另一個 session 後來對同一個檔做的修改**，還原時可能一起被蓋掉。

所以讓 Claude 跑會動到檔案的指令、或派 subagent 之前，先確認資料夾在 Git（替檔案存下每一版的工具）裡，而且目前的狀態已經 commit（存成一版），出事時才有地方退。Checkpoint 是給 session 內快速復原用的，要長久保留的版本歷史，繼續靠 Git[8]。

## 四、workflow 跟 agent，官方怎麼分

「workflow（工作流程）」跟「agent（代理）」這兩個詞常被混用，Anthropic 在〈Building effective agents〉裡給了明確定義：workflow 是「LLM 與工具依照預先寫好的程式路徑被協調運作的系統」；agent 則是「LLM 動態指揮自己的流程與工具使用方式，自己掌控要怎麼完成任務的系統」[7]。

用白話說：workflow 是你事先規劃好先做 A、再做 B、最後做 C，模型只是照著這條路走；agent 是你只講目標，模型自己決定要先做 A 還是先做 B，做完 A 發現不對，自己改去做 D。前面「找失效連結」的例子，就是後者，沒有人事先寫好「第一步搜尋、第二步比對」，是模型自己拆解出這個順序的。

Anthropic 也提醒，agent 要能自主運作，關鍵是每一步都要能從環境裡拿到「真實回饋」，例如工具呼叫的結果或程式碼的執行輸出，用這些回饋確認自己的進度，不是憑自己「感覺應該做完了」就結束[7]。這正是本站另一頁〈把 AI 代理的工作環境設計得可靠〉要處理的問題：怎麼確保這個回饋機制是可信的，不是自己騙自己。

## 五、代理迴圈：一輪怎麼跑

<figure class="diagram">
<svg class="dg-wide" viewBox="0 0 770 372" role="img" aria-labelledby="dgloop-w">
<title id="dgloop-w">代理迴圈，圖上的方塊可以點。你給目標，代理蒐集脈絡、呼叫工具採取行動、驗證結果；沒做完或做錯就再來一輪，確認完成才回報給你。</title>
<defs><marker id="dgloop-hw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<a href="#一聊天機器人跟-agent差在哪裡" aria-label="你：跳到聊天機器人跟 agent 差在哪裡"><rect class="dg-box" x="10" y="140" width="112" height="60" rx="8"/><text class="dg-t" x="66" y="166" text-anchor="middle">你</text><text class="dg-s" x="66" y="186" text-anchor="middle">下指令或目標</text></a>
<a href="#二上下文視窗為什麼會滿滿了會怎樣" aria-label="蒐集脈絡：跳到上下文視窗"><rect class="dg-key" x="196" y="140" width="172" height="60" rx="8"/><text class="dg-t" x="282" y="166" text-anchor="middle">① 蒐集脈絡</text><text class="dg-s" x="282" y="186" text-anchor="middle">讀檔、搜尋、看目前狀態</text></a>
<a href="#三工具權限與沙箱為什麼要先問過你" aria-label="採取行動：跳到工具權限與沙箱"><rect class="dg-key" x="440" y="26" width="140" height="60" rx="8"/><text class="dg-t" x="510" y="52" text-anchor="middle">② 採取行動</text><text class="dg-s" x="510" y="72" text-anchor="middle">決定並呼叫工具</text></a>
<a href="extensions.html" aria-label="工具：打開 SKILL、Plugin、MCP 與 Subagent"><rect class="dg-box" x="656" y="16" width="104" height="80" rx="8"/><text class="dg-t" x="704" y="40" text-anchor="middle">工具</text><text class="dg-l" x="748" y="32" text-anchor="middle">↗</text><text class="dg-s" x="708" y="62" text-anchor="middle">改檔、跑指令</text><text class="dg-s" x="708" y="81" text-anchor="middle">查資料</text></a>
<a href="harness.html" aria-label="驗證結果：打開把 AI 代理的工作環境設計得可靠"><rect class="dg-key" x="418" y="254" width="196" height="60" rx="8"/><text class="dg-t" x="510" y="280" text-anchor="middle">③ 驗證結果</text><text class="dg-l" x="601" y="271" text-anchor="middle">↗</text><text class="dg-s" x="516" y="300" text-anchor="middle">跑測試、重讀檔案、對照目標</text></a>
<path class="dg-line" d="M122,170 L194,170" marker-end="url(#dgloop-hw)"/>
<text class="dg-l" x="158" y="161" text-anchor="middle">目標</text>
<path class="dg-sig" d="M330,138 L438,76" marker-end="url(#dgloop-hw)"/>
<path class="dg-sig" d="M510,88 L510,252" marker-end="url(#dgloop-hw)"/>
<path class="dg-sig" d="M430,252 L332,202" marker-end="url(#dgloop-hw)"/>
<path class="dg-line" d="M582,46 L654,46" marker-end="url(#dgloop-hw)"/>
<path class="dg-line" d="M654,70 L582,70" marker-end="url(#dgloop-hw)"/>
<text class="dg-l" x="618" y="38" text-anchor="middle">呼叫</text>
<text class="dg-l" x="618" y="87" text-anchor="middle">結果回傳</text>
<text class="dg-s" x="440" y="164" text-anchor="middle">沒做完或做錯</text>
<text class="dg-s" x="440" y="184" text-anchor="middle">就再來一輪</text>
<path class="dg-ok" d="M510,316 L510,338 L66,338 L66,204" marker-end="url(#dgloop-hw)"/>
<text class="dg-s" x="288" y="360" text-anchor="middle">④ 確認完成，回報給你</text>
</svg>
<svg class="dg-narrow" viewBox="0 0 340 464" role="img" aria-labelledby="dgloop-n">
<title id="dgloop-n">代理迴圈，圖上的方塊可以點。你給目標，代理蒐集脈絡、呼叫工具採取行動、驗證結果；沒做完或做錯就再來一輪，確認完成才回報給你。</title>
<defs><marker id="dgloop-hn" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="dg-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>
<a href="#一聊天機器人跟-agent差在哪裡" aria-label="你：跳到聊天機器人跟 agent 差在哪裡"><rect class="dg-box" x="50" y="10" width="184" height="56" rx="8"/><text class="dg-t" x="142" y="34" text-anchor="middle">你</text><text class="dg-s" x="142" y="54" text-anchor="middle">下指令或目標</text></a>
<path class="dg-line" d="M142,66 L142,98" marker-end="url(#dgloop-hn)"/>
<a href="#二上下文視窗為什麼會滿滿了會怎樣" aria-label="蒐集脈絡：跳到上下文視窗"><rect class="dg-key" x="50" y="100" width="184" height="60" rx="8"/><text class="dg-t" x="142" y="125" text-anchor="middle">① 蒐集脈絡</text><text class="dg-s" x="142" y="147" text-anchor="middle">讀檔、搜尋、看目前狀態</text></a>
<path class="dg-sig" d="M142,160 L142,192" marker-end="url(#dgloop-hn)"/>
<a href="#三工具權限與沙箱為什麼要先問過你" aria-label="採取行動：跳到工具權限與沙箱"><rect class="dg-key" x="50" y="194" width="150" height="60" rx="8"/><text class="dg-t" x="125" y="219" text-anchor="middle">② 採取行動</text><text class="dg-s" x="125" y="241" text-anchor="middle">決定並呼叫工具</text></a>
<a href="extensions.html" aria-label="工具：打開 SKILL、Plugin、MCP 與 Subagent"><rect class="dg-box" x="238" y="180" width="94" height="88" rx="8"/><text class="dg-t" x="282" y="204" text-anchor="middle">工具</text><text class="dg-l" x="320" y="196" text-anchor="middle">↗</text><text class="dg-s" x="285" y="228" text-anchor="middle">改檔、跑指令</text><text class="dg-s" x="285" y="250" text-anchor="middle">查資料</text></a>
<path class="dg-line" d="M202,214 L236,214" marker-end="url(#dgloop-hn)"/>
<path class="dg-line" d="M236,236 L202,236" marker-end="url(#dgloop-hn)"/>
<path class="dg-sig" d="M142,254 L142,286" marker-end="url(#dgloop-hn)"/>
<a href="harness.html" aria-label="驗證結果：打開把 AI 代理的工作環境設計得可靠"><rect class="dg-key" x="50" y="288" width="184" height="60" rx="8"/><text class="dg-t" x="142" y="313" text-anchor="middle">③ 驗證結果</text><text class="dg-l" x="222" y="304" text-anchor="middle">↗</text><text class="dg-s" x="142" y="335" text-anchor="middle">跑測試、重讀檔案、對照目標</text></a>
<path class="dg-sig" d="M50,318 L30,318 L30,130 L48,130" marker-end="url(#dgloop-hn)"/>
<text class="dg-l" x="19" y="224" text-anchor="middle" transform="rotate(-90 19 224)">沒做完或做錯，就再來一輪</text>
<path class="dg-ok" d="M142,348 L142,392" marker-end="url(#dgloop-hn)"/>
<a href="#一聊天機器人跟-agent差在哪裡" aria-label="回報給你：跳到聊天機器人跟 agent 差在哪裡"><rect class="dg-you" x="50" y="394" width="184" height="50" rx="8"/><text class="dg-t" x="142" y="424" text-anchor="middle">④ 確認完成，回報給你</text></a>
</svg>
<figcaption>橘色是代理自己重複跑的迴圈：看情況、動手、檢查，沒做完或做錯就再跑一輪，三個階段會依上一步的結果交錯進行。工具回傳的結果會變成新的脈絡。你隨時可以插話、改方向，任務完成或你叫它停下來才結束[1]。</figcaption>
<p class="dg-hint">點圖上的方塊，看相關的說明；標 ↗ 的會打開另一頁。</p>
</figure>

圖裡的四步展開如下，編號跟圖上一樣：

1. **蒐集脈絡**：你下指令或目標後，Agent 讀檔、搜尋、查看目前狀態，弄清楚現在的情況是什麼。
2. **採取行動**：呼叫工具，例如編輯檔案、執行指令、查資料。工具回傳的結果會變成新的脈絡，Agent 看過再決定要繼續查、繼續動手，還是進到驗證。讀檔、搜尋、跑測試也都是呼叫工具，圖上只畫在這一步。
3. **驗證結果**：跑測試、重新讀一次檔案、對照原本的目標，確認做對了沒有。沒做完或做錯了，就回到步驟 1，看過現況再動手。
4. **回報**：確認任務完成，停下來，把結果回報給你。

你隨時可以在任何一步插話，改變方向或補充資訊。

這個迴圈會一直重複，直到任務完成或你叫它停下來為止[1]。

## 資料來源

| 標記 | 來源 | URL |
|---|---|---|
| [1] | How Claude Code works（agentic loop） | <https://code.claude.com/docs/en/how-claude-code-works> |
| [2] | 同上，The context window 一節 | <https://code.claude.com/docs/en/how-claude-code-works> |
| [3] | Effective context engineering for AI agents（context rot） | <https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents> |
| [4] | Best practices for Claude Code（反覆修正同一錯誤時改用 `/clear`） | <https://code.claude.com/docs/en/best-practices> |
| [5] | Choose a permission mode（Claude Code 的權限模式） | <https://code.claude.com/docs/en/permission-modes> |
| [6] | Codex sandboxing（三段式沙箱模式、核准政策） | <https://learn.chatgpt.com/docs/sandboxing> |
| [7] | Building effective agents（workflow 與 agent 的定義） | <https://www.anthropic.com/engineering/building-effective-agents> |
| [8] | Checkpointing（`/rewind` 的追蹤範圍與限制） | <https://code.claude.com/docs/en/checkpointing> |

延伸：[SKILL、Plugin、MCP 與 Subagent](extensions.md)｜[把 AI 代理的工作環境設計得可靠](harness.md)
