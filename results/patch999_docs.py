from pathlib import Path

log_path = Path("docs/research-log.md")
text = log_path.read_text(encoding="utf-8")
anchor = "## 2026-12-17 #998: polite future movement yes/no(行きますか/行ってきますか)\n"
entry = """## 2026-12-17 #999: negative polite terminal か(見ませんでしたか)

- 問い: #993 residual の negative polite(`見ませんでしたか`)が本当に morphology 未対応なのか
- 発見: morphology と cross-register matching は既に開通していた——`見ませんでした？` は casual negative memory へ echo し、godan inverse(`読みませんでした`↔`読まなかった`)も完通。欠落は terminal `か` without `？` の routing だけで、negative branch が literal `？` を要求していたため question marker 付きの自然形ほど honest fallback になっていた
- 修正: polite negative terminal `ませんでしたか` を interrogative-only marker として `ませんでした？` 相当へ正規化——parse_experience の branch gate 前と parse_negative_casual_event_query の両方に適用。casual `なかったか` は recollection/self-talk ambiguity で scope 外
- 検証: game999 fixture(英字新聞/木彫人形——exact-string pin で collision 回避)、casual write→polite terminal-か query、explicit-time、polite write→casual inverse、wrong verb honest fallback 完通
- 検証: event suite 1600 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 13ms

"""
if anchor not in text:
    raise SystemExit("research-log anchor not found")
text = text.replace(anchor, entry + anchor, 1)
log_path.write_text(text, encoding="utf-8")

handover_path = Path("docs/handover.md")
text = handover_path.read_text(encoding="utf-8")
anchor = "- #998: polite future movement yes/no——"
line = "- #999: negative polite terminal か——`映画を見ませんでしたか` の routing gap を closure(morphology/cross-register matching は既存だった)。casual bare `なかったか` と non-movement polite future は backlog\n"
if anchor not in text:
    raise SystemExit("handover anchor not found")
text = text.replace(anchor, line + anchor, 1)
handover_path.write_text(text, encoding="utf-8")
