#!/usr/bin/env python3
"""內容 wireframe 產生器（只用 Python 標準函式庫）。

  wireframe.py gallery -o gallery.html      所有版型的空白圖
  wireframe.py spec -o layouts.md           版型規格表
  wireframe.py build content.json -o x.html 填入文案、檢查字數

LAYOUTS 是版型與字數的唯一來源；改完請重跑 gallery 與 spec。
"""
import argparse
import html
import json
import math
import re
import sys
from pathlib import Path

TOLERANCE = 1.2  # 「約 N 字」容許多 20%，再多版面會多折一行

# 欄位：鍵 -> (名稱, 約幾字)；字數 None 代表圖片，內容填「畫面描述」
HEAD = {"title": ("大標題", 15), "subtitle": ("副標題", 30)}
LAYOUTS = {
    "hero": {
        "name": "首屏主視覺", "use": "頁面第一屏，一眼說完「這是什麼、對誰有用」",
        "avoid": "頁面中段；一頁只用一次",
        "fields": {"tag": ("分類標籤", 8), "title": ("大標題", 15), "subtitle": ("副標題", 40),
                   "primary": ("主按鈕", 6), "secondary": ("次按鈕", 6), "image": ("主視覺圖或產品畫面", None)}},
    "three-points": {
        "name": "三欄重點", "use": "三個同等重要的優勢、特色或服務",
        "avoid": "重點有先後順序（改用「流程步驟」）",
        "fields": HEAD,
        "items": (3, 3, "重點", {"image": ("圖示或照片", None), "name": ("重點", 8), "desc": ("重點說明", 25)})},
    "split": {
        "name": "圖文並排", "use": "把一個功能或觀念講深，配一張有說服力的圖",
        "avoid": "沒有合適的圖",
        "fields": {"title": ("大標題", 15), "body": ("說明", 60), "link": ("連結文字", 8), "image": ("照片或產品畫面", None)},
        "items": (2, 4, "條列", {"text": ("條列重點", 15)})},
    "stats": {
        "name": "數據成效", "use": "用 3 到 4 個可查證的數字建立信任",
        "avoid": "數字沒有來源，或少於 3 個",
        "fields": {**HEAD, "source": ("資料來源與計算期間", 40)},
        "items": (3, 4, "數據", {"value": ("數字＋單位", 6), "label": ("指標名稱", 8), "desc": ("一句補充", 18)})},
    "steps": {
        "name": "流程步驟", "use": "導入流程、使用方式、合作時程",
        "avoid": "項目沒有先後順序（改用「三欄重點」）",
        "fields": HEAD,
        "items": (3, 5, "步驟", {"name": ("步驟名稱", 6), "desc": ("這一步做什麼", 25), "time": ("所需時間或產出", 8)})},
    "layers": {
        "name": "系統架構分層", "use": "說明從設備、傳輸、平台到應用怎麼串起來",
        "avoid": "讀者只想知道好處，不需要懂架構",
        "fields": HEAD,
        "items": (3, 5, "層級", {"name": ("層級名稱", 6), "desc": ("這層負責什麼", 25), "parts": ("包含的產品或技術", 20)})},
    "product-screen": {
        "name": "產品畫面標註", "use": "用一張大畫面介紹軟體的主要功能",
        "avoid": "還沒有真實產品畫面",
        "fields": {**HEAD, "image": ("產品畫面截圖", None)},
        "items": (3, 4, "標註", {"name": ("功能名稱", 8), "desc": ("使用者能做到什麼", 20)})},
    "compare": {
        "name": "比較表", "use": "導入前後、方案之間、規格之間的差異",
        "avoid": "只有一兩項差異；點名競爭對手",
        "fields": {**HEAD, "col_a": ("左欄名稱", 8), "col_b": ("右欄名稱（主推）", 8)},
        "items": (3, 6, "比較項", {"aspect": ("比較項目", 6), "a": ("左欄內容", 15), "b": ("右欄內容", 15)})},
    "case": {
        "name": "客戶案例", "use": "用一個真實客戶證明做得到",
        "avoid": "客戶尚未同意公開",
        "fields": {"image": ("客戶場域照片", None), "client": ("客戶名稱或產業", 10), "title": ("成果標題", 20),
                   "challenge": ("遇到的問題", 35), "solution": ("怎麼解決", 35), "result": ("可量化的結果", 25),
                   "quote": ("客戶原話", 40), "person": ("受訪者職稱", 10)}},
    "faq-cta": {
        "name": "常見問題＋聯絡", "use": "頁尾，排除最後疑慮並引導聯絡",
        "avoid": "頁面開頭",
        "fields": {"title": ("大標題", 12), "subtitle": ("聯絡引導", 30), "primary": ("主按鈕", 6)},
        "items": (3, 6, "問答", {"q": ("客戶會問的問題", 20), "a": ("直接回答", 60)})},
    "logo-wall": {
        "name": "客戶 Logo 牆", "use": "用客戶或夥伴名單快速建立信任，常接在首屏下方",
        "avoid": "標誌還沒取得授權，或不到 6 個",
        "fields": {"title": ("一句標題", 20)},
        "items": (6, 12, "標誌", {"name": ("客戶名稱", 8)})},
    "pricing": {
        "name": "方案比價", "use": "三個方案並排，幫客戶判斷自己適合哪一個",
        "avoid": "方案內容或計價方式還沒定案",
        "fields": {**HEAD, "note": ("計價說明或但書", 40)},
        "items": (3, 3, "方案", {"name": ("方案名稱", 6), "fit": ("適合誰", 15), "price": ("價格或計價方式", 8),
                               "f1": ("包含項目一", 12), "f2": ("包含項目二", 12), "f3": ("包含項目三", 12), "f4": ("包含項目四", 12),
                               "cta": ("按鈕", 6)})},
    "spec-table": {
        "name": "產品規格表", "use": "硬體單品頁，讓採購和工程人員確認規格",
        "avoid": "介紹產品好處（改用「三欄重點」）",
        "fields": {"image": ("產品照片", None), "title": ("產品名稱", 15), "model": ("型號", 10), "download": ("下載按鈕", 6)},
        "items": (4, 10, "規格", {"name": ("規格項目", 8), "value": ("規格內容", 20)})},
}
OPTIONS = {"split": {"image_side": ("left", "right")}, "pricing": {"featured": ("none", "1", "2", "3")}}
BLANK_ITEMS = {"steps": 4, "stats": 4, "layers": 4, "compare": 4, "product-screen": 4, "logo-wall": 6, "spec-table": 6}


def count(text):
    """中文字與全形標點算 1，英文、數字、半形符號算 0.5，空白不算。"""
    return math.ceil(sum(0.5 if ord(c) < 0x2E80 and c not in "—…“”‘’" else 1 for c in text if not c.isspace()))


def is_pending(text):
    return bool(re.search(r"\[待補", text))


class Section:
    """依版型畫一個區塊；沒有文案的格子顯示虛線與字數規格。"""

    def __init__(self, layout, content, report):
        self.id, self.spec, self.c, self.report = layout, LAYOUTS[layout], content, report
        self.blank = not content
        rng = self.spec.get("items")
        self.items = content.get("items") or ([{}] * BLANK_ITEMS.get(layout, 3) if rng else [])

    def slot(self, key, cls="", item=None, n=None):
        fields = self.spec["items"][3] if n is not None else self.spec["fields"]
        label, limit = fields[key]
        if n is not None and key in ("name", "text", "aspect", "q", "value"):
            label = f"{label} {n}"
        text = str((item if n is not None else self.c).get(key, "")).strip()
        kind = "img" if limit is None else "txt"
        hint = label if limit is None else f"{label}（約 {limit} 字）"
        if not text:
            if not self.blank:
                self.report["empty"].append(label)
            return f'<div class="s {kind} {cls}"><span>{hint}</span></div>'
        note, state = "", "on"
        if is_pending(text):
            state = "on todo"
            self.report["pending"].append(f"{label}：{text}")
        elif limit is not None:
            size, top = count(text), math.floor(limit * TOLERANCE)
            if size > top:
                state = "on over"
                self.report["over"].append(f"{label}：{size} 字，上限 {top} 字")
                note = f"<em>{size} 字，請刪 {size - top} 字</em>"
        cap = f"<b>{html.escape(label)}</b>" if kind == "img" else ""
        return f'<div class="s {kind} {state} {cls}">{cap}<span>{html.escape(text)}</span>{note}</div>'

    def each(self, fn, cls):
        return f'<div class="{cls}" style="--n:{len(self.items)}">' + "".join(
            fn(lambda k, c="", i=i, n=n: self.slot(k, c, i, n), n) for n, i in enumerate(self.items, 1)) + "</div>"

    def head(self):
        return f'<div class="head">{self.slot("title", "h")}{self.slot("subtitle", "sub")}</div>'

    def render(self):
        f, e, h = self.slot, self.each, self.head
        if self.id == "hero":
            return (f'<div class="two"><div class="col">{f("tag", "short")}{f("title", "h big")}{f("subtitle", "tall")}'
                    f'<div class="row">{f("primary", "btn main")}{f("secondary", "btn")}</div></div>{f("image", "fill")}</div>')
        if self.id == "three-points":
            return h() + e(lambda s, n: f'<div class="card mid">{s("image")}{s("name", "h3 w75")}{s("desc", "tall")}</div>', "grid")
        if self.id == "split":
            text = (f'<div class="col">{f("title", "h")}{f("body", "tall")}'
                    + e(lambda s, n: f'<div class="bullet"><i></i>{s("text")}</div>', "stack") + f'{f("link", "short")}</div>')
            pic = f("image", "fill")
            return f'<div class="two">{text + pic if self.c.get("image_side") == "right" else pic + text}</div>'
        if self.id == "stats":
            return h() + e(lambda s, n: f'<div class="card mid">{s("value", "num")}{s("label", "h3 w75")}{s("desc", "tall")}</div>', "grid") + f("source", "foot")
        if self.id == "steps":
            return h() + e(lambda s, n: f'<div class="step"><i class="dot">{n}</i><div class="card">{s("name", "h3")}{s("desc", "tall")}{s("time", "short")}</div></div>', "grid steps")
        if self.id == "layers":
            return h() + e(lambda s, n: f'<div class="card layer">{s("name", "h3")}{s("desc")}{s("parts")}</div>', "stack layers")
        if self.id == "product-screen":
            return h() + f'<div class="screen">{f("image", "fill")}' + e(lambda s, n: f'<div class="bullet"><i class="dot">{n}</i><div class="col">{s("name", "h3")}{s("desc")}</div></div>', "stack notes") + "</div>"
        if self.id == "compare":
            top = f'<div class="tr th"><div class="corner"></div>{f("col_a", "h3")}{f("col_b", "h3 pick")}</div>'
            return h() + f'<div class="table">{top}' + e(lambda s, n: f'<div class="tr">{s("aspect", "h3")}{s("a")}{s("b", "pick")}</div>', "rows") + "</div>"
        if self.id == "case":
            return (f'<div class="two case"><div class="col">{f("image", "fill")}<div class="card">{f("quote", "tall")}{f("person", "short")}</div></div>'
                    f'<div class="col">{f("client", "short")}{f("title", "h")}{f("challenge", "tall")}{f("solution", "tall")}{f("result", "tall h3")}</div></div>')
        if self.id == "logo-wall":
            return f'<div class="head">{f("title", "h wide")}</div>' + e(lambda s, n: s("name", "logo"), "logos")
        if self.id == "pricing":
            star = str(self.c.get("featured", "none"))
            return h() + e(lambda s, n: f'<div class="card{" star" if star == str(n) else ""}">{s("name", "h3")}{s("fit")}{s("price", "num")}'
                           f'<div class="stack">{"".join(f"""<div class="bullet"><i></i>{s(k)}</div>""" for k in ("f1", "f2", "f3", "f4"))}</div>{s("cta", "btn main")}</div>', "grid") + f("note", "foot")
        if self.id == "spec-table":
            return (f'<div class="two case"><div class="col">{f("image", "fill")}</div><div class="col">{f("title", "h")}{f("model", "short")}'
                    + e(lambda s, n: f'<div class="tr spec">{s("name", "h3")}{s("value")}</div>', "rows") + f'{f("download", "btn main")}</div></div>')
        return (f'<div class="two faq"><div class="col">{f("title", "h")}{f("subtitle", "tall")}{f("primary", "btn main")}</div>'
                + e(lambda s, n: f'<div class="card">{s("q", "h3")}{s("a", "tall")}</div>', "stack") + "</div>")


CSS = """
:root{color-scheme:light;--ink:#1f2937;--mute:#5b6472;--box:#e5e7eb;--dash:#8b93a1;--line:#d1d5db;--bad:#b42318}
*{box-sizing:border-box;margin:0}
body{background:#f6f7f8;color:var(--ink);font:15px/1.6 "PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif;padding:40px 20px}
main{max-width:1200px;margin:auto;display:grid;gap:48px}
h1{font-size:28px;line-height:1.3}header p,.meta p{color:var(--mute)}
nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin-top:14px}a{color:inherit;text-underline-offset:3px}
.meta{margin-bottom:12px}.meta h2{font-size:19px}.meta code{font-size:13px;color:var(--mute);font-weight:400;margin-left:8px}
.frame{background:#fff;border:1.5px solid #9ca3af;border-radius:10px;padding:28px;display:grid;gap:20px}
.head{display:grid;gap:10px;justify-items:center;text-align:center}.head .h{width:min(100%,460px)}.head .sub{width:min(100%,660px)}
.s{background:var(--box);border:1.5px dashed var(--dash);border-radius:4px;padding:8px 12px;display:grid;place-content:center;text-align:center;min-width:0;overflow-wrap:anywhere}
.s.on{border:1px solid var(--line);background:#fff}.s.txt.on{place-content:center stretch;text-align:inherit}
.s.on.img{background:var(--box);color:var(--mute);font-size:14px}.s.img b{display:block;color:var(--ink)}
.s.over{border:1.5px solid var(--bad)}.s.over em{display:block;font-style:normal;font-size:13px;font-weight:400;color:var(--bad)}
.s.todo{border:1.5px dashed #92610a;background:#fdf6e3}
.img{min-height:104px}.tall{min-height:58px}.fill{min-height:260px;height:100%}
.on.h{font-size:24px;font-weight:700;line-height:1.35}.on.big{font-size:27px}.on.h3{font-weight:700}.on.num{font-size:28px;font-weight:700}
.num{min-height:64px}.short{width:fit-content;min-width:150px;max-width:100%}.btn{min-width:130px;width:fit-content}.s.txt.on.btn{text-align:center;font-weight:700}
.btn.main{border-color:var(--ink);border-width:2px}.foot{color:var(--mute);font-size:14px}.w75{width:75%;justify-self:center}
.col,.stack,.rows{display:grid;gap:12px;align-content:start;min-width:0}.row{display:flex;gap:12px;flex-wrap:wrap}
.two{display:grid;grid-template-columns:1fr 1fr;gap:28px;align-items:center}.two.faq{grid-template-columns:2fr 3fr;align-items:start}
.two.case{align-items:stretch}.case>.col{align-content:stretch}
.grid{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:20px}
.card{border:1.5px solid var(--line);border-radius:8px;padding:16px;display:grid;gap:12px;align-content:start;min-width:0}.card.mid{text-align:center}
.bullet{display:grid;grid-template-columns:auto 1fr;gap:12px;align-items:center}.bullet>i{width:8px;height:8px;border-radius:50%;background:var(--dash)}
i.dot{width:30px;height:30px;border-radius:50%;background:var(--ink);color:#fff;font-style:normal;font-weight:700;font-size:14px;display:grid;place-content:center;flex:none}
.step{display:grid;gap:12px;grid-template-rows:auto 1fr;position:relative}.step:not(:last-child)::before{content:"";position:absolute;top:14px;left:38px;right:-12px;border-top:2px solid var(--line)}
.layer{grid-template-columns:1fr 2fr 2fr}.layers{gap:22px}.layer{position:relative;align-content:center}.layer:not(:last-child)::after{content:"";position:absolute;left:50%;top:100%;height:22px;border-left:2px solid var(--dash)}
.screen{display:grid;grid-template-columns:2fr 1fr;gap:28px}.screen .fill{min-height:360px}.notes{align-content:space-between}.notes .bullet{align-items:start}.notes .col{gap:6px}
.table,.rows{display:grid;gap:10px}.tr{display:grid;grid-template-columns:1fr 2fr 2fr;gap:10px}.tr.spec{grid-template-columns:2fr 3fr}.s.pick{border-color:var(--ink)}
.logos{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:14px}.s.txt.logo{min-height:84px;text-align:center}.head .wide{width:min(100%,660px)}.card.star{border:2px solid var(--ink)}
@media(max-width:760px){body{padding:24px 14px}.frame{padding:16px}.two,.two.faq,.grid,.screen{grid-template-columns:minmax(0,1fr)}.layer,.tr{grid-template-columns:minmax(0,1fr)}.corner{display:none}
.tr.spec{grid-template-columns:2fr 3fr}.logos{grid-template-columns:repeat(2,minmax(0,1fr))}.tr:not(.spec){border:1.5px solid var(--line);border-radius:8px;padding:12px}.fill,.screen .fill{min-height:180px}.step::before{display:none}.on.big{font-size:26px}}
@media print{body{background:#fff;padding:0}.block{break-inside:avoid}}
"""


def page(title, intro, blocks, nav=""):
    return (f'<!DOCTYPE html>\n<html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><meta name="claude:search" content="{html.escape(title)}。{html.escape(intro)}灰階線框圖，每格標示內容與字數。"><style>{CSS}</style></head><body><main><header><h1>{html.escape(title)}</h1>'
            f'<p>{html.escape(intro)}</p>{nav}</header>{"".join(blocks)}</main></body></html>\n')


def block(no, sid, text, frame):
    return (f'<section class="block" id="b{no}"><div class="meta"><h2>{no}. {html.escape(LAYOUTS[sid]["name"])}<code>{sid}</code></h2>'
            f'<p>{html.escape(text)}</p></div><div class="frame">{frame}</div></section>')


def gallery():
    blocks = [block(n, k, f'適合：{v["use"]}。不適合：{v["avoid"]}。', Section(k, {}, {}).render()) for n, (k, v) in enumerate(LAYOUTS.items(), 1)]
    nav = "<nav>" + "".join(f'<a href="#b{n}">{n}. {v["name"]}</a>' for n, v in enumerate(LAYOUTS.values(), 1)) + "</nav>"
    return page(f"{len(LAYOUTS)} 種內容版型", "先依內容目的挑版型，再照格子裡的字數寫。中文一字算 1，英文與數字算 0.5。", blocks, nav)


def spec():
    out = [f"# {len(LAYOUTS)} 種版型規格", "", "由 `scripts/wireframe.py spec` 產生，請勿手改。字數為「約」，最多可多 20%。", ""]
    for n, (k, v) in enumerate(LAYOUTS.items(), 1):
        out += [f'## {n}. {v["name"]} `{k}`', "", f'- 適合：{v["use"]}', f'- 不適合：{v["avoid"]}']
        out += [f'- 選項 `{o}`：{" / ".join(vals)}（預設 {vals[0]}）' for o, vals in OPTIONS.get(k, {}).items()]
        out += ["", "| 欄位 | 內容 | 字數 |", "|---|---|---|"]
        row = lambda key, f: f"| `{key}` | {f[0]} | {'畫面描述' if f[1] is None else f'約 {f[1]} 字'} |"
        out += [row(key, f) for key, f in v["fields"].items()]
        if "items" in v:
            lo, hi, name, fields = v["items"]
            out += [row(f"items[].{key}", f) for key, f in fields.items()]
            out += ["", f"`items`（{name}）數量：{lo if lo == hi else f'{lo} 到 {hi}'} 個"]
        out.append("")
    return "\n".join(out)


def validate(data):
    errs = []
    if not isinstance(data, dict) or not isinstance(data.get("sections"), list) or not data["sections"]:
        return ["最外層需要 sections 清單，至少一個區塊"]
    for n, s in enumerate(data["sections"], 1):
        k = s.get("layout")
        if k not in LAYOUTS:
            errs.append(f"區塊 {n}：沒有版型 {k!r}，可用：{', '.join(LAYOUTS)}")
            continue
        c, v = s.get("content", {}), LAYOUTS[k]
        allowed = set(v["fields"]) | set(OPTIONS.get(k, {})) | ({"items"} if "items" in v else set())
        errs += [f"區塊 {n}（{k}）：沒有欄位 {x}" for x in c if x not in allowed]
        errs += [f"區塊 {n}（{k}）：{o} 只能是 {' / '.join(vals)}" for o, vals in OPTIONS.get(k, {}).items() if o in c and c[o] not in vals]
        if c.get("items"):
            lo, hi, name, fields = v.get("items", (0, 0, "", {}))
            if "items" in v and not lo <= len(c["items"]) <= hi:
                errs.append(f"區塊 {n}（{k}）：{name}要 {lo} 到 {hi} 個，現在 {len(c['items'])} 個")
            errs += [f"區塊 {n}（{k}）：items 沒有欄位 {x}" for i in c["items"] for x in i if x not in fields]
    return errs


def build(data):
    blocks, over = [], 0
    for n, s in enumerate(data["sections"], 1):
        rep = {"over": [], "pending": [], "empty": []}
        frame = Section(s["layout"], s.get("content", {}), rep).render()
        blocks.append(block(n, s["layout"], s.get("purpose") or LAYOUTS[s["layout"]]["use"], frame))
        over += len(rep["over"])
        print(f'{n}. {LAYOUTS[s["layout"]]["name"]}：' + ("全部通過" if not any(rep.values()) else ""))
        for key, name in (("over", "超字"), ("pending", "待補"), ("empty", "未填")):
            for line in rep[key]:
                print(f"   {name}｜{line}")
    return page(data.get("title", "內容 wireframe"), data.get("intro", ""), blocks), over


def main():
    for stream in (sys.stdout, sys.stderr):  # Windows 主控台預設不是 UTF-8
        stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=["gallery", "spec", "build"])
    p.add_argument("content", nargs="?")
    p.add_argument("-o", "--out", required=True)
    a = p.parse_args()
    over = 0
    if a.cmd == "build":
        if not a.content:
            p.error("build 需要 content.json")
        data = json.loads(Path(a.content).read_text(encoding="utf-8-sig"))
        errs = validate(data)
        if errs:
            sys.exit("內容檔有誤：\n" + "\n".join(errs))
        text, over = build(data)
    else:
        text = gallery() if a.cmd == "gallery" else spec()
    Path(a.out).write_text(text, encoding="utf-8")
    print(f"已寫入 {a.out}")
    if over:
        print(f"有 {over} 處超字，請縮短後重跑")
        sys.exit(2)


if __name__ == "__main__":
    main()
