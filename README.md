# Landing Page Style

這是一組給 AI 助手用的頁面風格與內容版型，支援 **Claude Code、Codex、Antigravity**。裝好後只要說「用 ○○ 風格做一頁…」，AI 就會照規格做活動頁或 landing page。寫內容的人也可以先用 `content-wireframe` 排版型、照字數寫文案，再交給設計。

## 1. 安裝（只需一次）

先複製這個 GitHub 頁面的網址。再選你在用的工具，把指令貼到終端機，一次貼一行；指令裡的「貼上網址」要換成剛才複製的網址。裝完重開該工具。

### Claude Code（含 Claude 桌面版的 Code 分頁）

```bash
claude plugin marketplace add 貼上網址
```

```bash
claude plugin install landingpage-style@landingpage-style
```

### Codex

```bash
codex plugin marketplace add 貼上網址
```

```bash
codex plugin add landingpage-style@landingpage-style
```

### Antigravity

需要 Antigravity 的指令工具 `agy`，還沒有的話先照[官方說明](https://antigravity.google/docs/getting-started?tab=cli)安裝。第一次用要登入，選好方案才算完成：

```bash
agy login
```

```bash
agy plugin install 貼上網址
```

## 2. 三套風格怎麼選

| 風格 | Skill | 長相 | 適合 |
|---|---|---|---|
| **手繪風** | `hand-drawn-style` | 白底、柔影大圓角卡片、手繪網點插畫 | 親切明亮、需要插畫說明步驟的活動頁 |
| **科技風格** | `tech-style` | 深色底、青綠圓點馬賽克、玻璃卡片；不用插畫、不用漸層 | 強調數據、平台、AI 的深色頁 |
| **簡約風** | `minimal-style` | 白與淺灰交替、細框扁平卡片、只在重點數字上用深青；沒有圖片 | 以規格、痛點、流程為主的產品頁 |

另附 `riso-illustration`：手繪風用的網點插畫工具（SVG 濾鏡 + 用 Chrome 輸出 PNG）。

## 3. 怎麼下指令

直接說風格名稱和要做什麼，例如：

- 「用**手繪風**做一頁節能補助活動頁，分成 hero、適用對象、四個步驟、CTA」
- 「用**科技風格**做能源管理平台的介紹頁」
- 「用**簡約風**做一款量測硬體的產品規格頁」
- 「幫這頁畫四張**手繪風插畫**：清冊、量測、分析、報告」

也可以直接點名 skill：

| 工具 | 寫法 |
|---|---|
| Claude Code | `/landingpage-style:content-wireframe` |
| Codex | `$landingpage-style:content-wireframe` |
| Antigravity | `/content-wireframe` |

## 4. 寫內容：先排版型再寫字

`content-wireframe` 內建 13 種版型：首屏主視覺、三欄重點、圖文並排、數據成效、流程步驟、系統架構分層、產品畫面標註、比較表、客戶案例、常見問題＋聯絡、客戶 Logo 牆、方案比價、產品規格表。

把資料貼給 AI，例如：

- 「這份產品資料幫我**排成網頁區塊**」
- 「我要寫導入流程，**每格要寫幾個字**？」
- 「給我看有哪些**版型**」

AI 會選版型、照字數寫文案，產出灰階線框圖 `wireframe.html`。超字的格子是紅框，缺資料的格子標黃底「待補」。

## 5. 小提醒

- **文案、數據、客戶名稱要自己提供。** 規格要求不編造內容，沒給的地方 AI 會留空或標「示意」。
- **線框圖需要 Python 3**，不用另外安裝套件。沒有 Python 時，AI 會改用表格交付文案和字數。
- **產插畫需要 Node 18 以上和 Chrome。** 只做頁面的話不需要。找不到 Chrome 時，設定 `CHROME_PATH` 環境變數，指向 Chrome 或 Chromium 的執行檔。
- **想先看風格長相：** plugin 裡附了科技風格和簡約風的範例頁 `specimen.html`，用瀏覽器打開就能看。
- **字體都從 Google Fonts 載入**，不需要另外安裝。

## 6. 更新到最新版

更新後重開該工具。

### Claude Code

```bash
claude plugin marketplace update landingpage-style
```

```bash
claude plugin update landingpage-style@landingpage-style
```

### Codex

```bash
codex plugin marketplace upgrade landingpage-style
```

```bash
codex plugin add landingpage-style@landingpage-style
```

### Antigravity

重跑一次安裝指令，會直接換成新版（「貼上網址」一樣換成這個 GitHub 頁面的網址）：

```bash
agy plugin install 貼上網址
```

## 檔案結構

```
plugins/landingpage-style/skills/
├── hand-drawn-style/   DESIGN.md、SKILL.md、illustrations/build.mjs（批次產插畫的範例）
├── tech-style/         DESIGN.md、SKILL.md、specimen.html（風格範例頁）
├── minimal-style/      DESIGN.md、SKILL.md、specimen.html（風格範例頁）
├── riso-illustration/  SKILL.md、STYLE.md、濾鏡庫、渲染腳本、範例
└── content-wireframe/  SKILL.md、版型規格、版型圖鑑 gallery.html、線框圖產生腳本
```

三個工具共用同一份設定檔。改版時，`.claude-plugin/marketplace.json` 和 `plugins/landingpage-style/.claude-plugin/plugin.json` 的版本號要一起改。
