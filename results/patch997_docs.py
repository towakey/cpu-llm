from pathlib import Path

log_path = Path("docs/research-log.md")
text = log_path.read_text(encoding="utf-8")
anchor = "## 2026-12-16 #996: noun-list object retrieval(卵と牛乳とパン買った)\n"
entry = """## 2026-12-17 #997: round-trip future movement(行ってくる/行ってきます)

- 問い: `午後は買い物行ってくる` 系の round-trip future が write されない #996 backlog を開通できるか
- 設計: movement future lexicon に `行ってくる`/`行ってきます` を追加するだけ——canonical は既存 contract に従い casual は `行ってくる予定`、polite は verbatim `行ってきます`。ni-drop frame・intransitive-object corruption guard・casual/polite dedup key を同じ lexicon extension に追随させた。query は既存 future yes/no stem scan、cancel は既存 `行かない` negative movement path がそのまま効く
- 境界: bare `行ってきます` departure greeting は topic 不在で従来通り write しない。即時 departure state tracking(外出中/帰宅済み)は design-level deferred のまま。exact polite future yes/no(`行ってきますか`)は #993 記載の future-polite query backlog に残る
- 検証: game997 fixture(乾物屋/木工房——exact-string pin で collision 回避)、write→casual yes/no/experience/polite dedup/cancel/ni-drop echo 完通、非記憶 destination は honest dead-end。`午後は木工房行ってくる` も `今日...予定` に parse されることを probe 確認
- 検証: event suite 1598 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms。game728 は bare 土曜が crowded test date に解決され availability count compression で date-dependent false になっていたため explicit rare date へ pin(validation hardening、production semantics 不変)

"""
if anchor not in text:
    raise SystemExit("research-log anchor not found")
text = text.replace(anchor, entry + anchor, 1)
log_path.write_text(text, encoding="utf-8")

handover_path = Path("docs/handover.md")
text = handover_path.read_text(encoding="utf-8")
anchor = "- #996: noun-list retrieval——"
line = "- #997: round-trip future movement——`明日乾物屋に行ってくる`/`行ってきます` の write/query/cancel/ni-drop を lexicon extension で開通。bare departure greeting は従来維持、immediate state tracking と exact polite future yes/no は backlog\n"
if anchor not in text:
    raise SystemExit("handover anchor not found")
text = text.replace(anchor, line + anchor, 1)
handover_path.write_text(text, encoding="utf-8")
