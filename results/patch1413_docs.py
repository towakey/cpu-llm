from pathlib import Path
log = Path("docs/research-log.md")
text = log.read_text()
entry = """## 2026-12-20 実験#1413: try-form てみた/でみた strip closure

scan 901で発見した3つのlinked problemを1 normalizationでclosure:

1. write honest-None gap: `昨日泳いでみた`/`行ってみた`等のintransitive/movement try-formが未対応
2. **correction pairing corruption**: object frameはverbatim writeするが、aspect surfaceがaction matchingを阻害し`いや、2時間読んだ`が原本生存+date喪失writeのdouble-key corruption化
3. exact-form query denial: `読んでみた？`がmemory存在下でfallback denial

trial nuanceはadjunctで中核actionは発生済み——てきた/ておいたと同じentailment contractでnormalize_event_textにstrip追加(んで/いで sound-changeはcasual collapse、polite込み)。query pathはwrite-side normalizationが走らないため(scan 708 comment通り)、てしまった familyと同じ位置にquery collapse追加。

結果: write正規化、exact-form query echo、correction compose(date保持)全開通。
negative(`泳いでみなかった`)/future/conditionalは entailment不成立で非strip維持(honest-None)。
`てきた`系のquery anchor未対応(`泳いできた？`)は同型のminor residualとして記録——pin risk回避のため非接触。
"""
anchor = "## 2026-12-20"
idx = text.find(anchor)
text = text[:idx] + entry + "\n" + text[idx:]
log.write_text(text)

ho = Path("docs/handover.md")
htext = ho.read_text()
bullet = "- #1413: try-form てみた/でみた strip——write gap+correction pairing corruption+query denialを1 normalizationでclosure。teきた/teおいたと同じentailment contract。negative/future/conditional非strip維持。\n"
lines = htext.splitlines(keepends=True)
for i, l in enumerate(lines):
    if l.startswith("- #1412:"):
        lines.insert(i, bullet)
        break
ho.write_text("".join(lines))
print("docs ok")
