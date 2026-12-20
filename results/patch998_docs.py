from pathlib import Path

log_path = Path("docs/research-log.md")
text = log_path.read_text(encoding="utf-8")
anchor = "## 2026-12-17 #997: round-trip future movement(行ってくる/行ってきます)\n"
entry = """## 2026-12-17 #998: polite future movement yes/no(行きますか/行ってきますか)

- 問い: `明日図書館に行きますか` が honest-None、`行きます？` が casual canonical plan(`行く予定`)を false denial する register 不整合を safe slice で開通できるか(#993 residual / #997 後の直近残件)
- 設計: movement future に限定した closed-form query normalization——terminal `ますか`/`ますか？` を `ます？` へ正規化し、retrieval は stem substring ではなく exact-action equivalence(polite surface または casual+`予定`)で照合。objectless query で `実行する` のような無関係 plan に overfire しないことを probe 確認
- 境界: non-movement polite future(`映画を見ますか`)は stemming ambiguity が残るため scope 外で honest-None 維持。negative polite(`見ませんでしたか`)は別 slice。habitual 読みは casual nonpast と同じ既存の ambiguous contract を継承
- 検証: game998 fixture(陶芸房/骨董市/蕎麦打ち場/農産物直売所——exact-string pin で collision 回避)、casual write→polite query、polite write→polite query、round-trip 両方向が完通。wrong action/object は honest denial、non-movement polite は parse reject
- 検証: event suite 1599 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 13ms

"""
if anchor not in text:
    raise SystemExit("research-log anchor not found")
text = text.replace(anchor, entry + anchor, 1)
log_path.write_text(text, encoding="utf-8")

handover_path = Path("docs/handover.md")
text = handover_path.read_text(encoding="utf-8")
anchor = "- #997: round-trip future movement——"
line = "- #998: polite future movement yes/no——`明日図書館に行きますか`/`行ってきますか` を closed movement normalization+exact-action equivalence で開通。non-movement polite future と negative polite は backlog\n"
if anchor not in text:
    raise SystemExit("handover anchor not found")
text = text.replace(anchor, line + anchor, 1)
handover_path.write_text(text, encoding="utf-8")
