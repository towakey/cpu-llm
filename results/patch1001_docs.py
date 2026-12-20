from pathlib import Path
log = Path('docs/research-log.md')
text = log.read_text()
anchor = '## 2026-12-17 #1000: non-movement polite future yes/no(見ますか/働きますか)\n'
entry = '''## 2026-12-17 #1001: suru/godan-shi polite future(確認しますか/見直しますか)

- 問い: #1000 scope 外だった suru compounds(`確認しますか`)を、arbitrary noun lexicon なしで開通できるか
- 発見: closed noun lexicon は write 側が open suru frame を既に受け入れている以上、未登録 noun で必ず write-ack lying を残す。一方 `Xします` は noun+suru(`確認します`→`確認する`)と godan-shi(`見直します`→`見直す`)に structural ambiguity があるため、単一 reverse map では危険
- 設計: stem substring や noun lexicon ではなく、full exact candidate surfaces だけを照合する——polite query では `Xする予定`/`Xす予定` の両候補を exact action として見て、実際にその surface で書かれた memory だけに到達する。casual inverse(`確認する？`)は valid verb `Xする` の polite が常に `Xします` なので deterministic に逆引きする
- object-marked suru split(`製図をする`)は object action だけでは `する` になるため、objectless query の action が noun を供給するときだけ topic+action composite でも比較する。generic `資料をする` が勝手に別動詞化するわけではなく、query 側が `資料します/資料する` と明示した場合だけの exact composition
- 境界: non-shi で lexicon pair のない verbs(`編みます`)の terminal-か形は honest fallback 維持。非標準 surface そのものをユーザーが書いた場合(例: `見直する`)は候補衝突を原理的に区別できないが、照合は stored exact surface に限定される。habitual 読みは既存 contract
- 検証: game1001 fixture(装丁/発注/同人誌/見積書/型紙/製図)、casual/polite objectless・object-marked の双方向、godan-shi `型紙を見直す`→`見直しますか`、object-marked split `製図をする`→`製図しますか/製図する？`、wrong action/object honest denial 完通。#1000 fixture は supported になった `確認しますか`/`思い出しますか` の expectation を更新
- 検証: event suite 1602 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 17ms

'''
assert text.count(anchor) == 1
log.write_text(text.replace(anchor, entry + anchor))

handover = Path('docs/handover.md')
text = handover.read_text()
old = '''- #1000: non-movement polite future yes/no——`映画を見ますか`/`働きますか` を lexicon-validated pairs(38 verbs)+exact-action matching で開通。suru compounds(`確認しますか`)と lexicon 未登録 verbs は backlog ai-chat #1000/id912
'''
new = '''- #1001: suru/godan-shi polite future——`確認しますか`/`製図しますか`/`見直しますか` と inverse `確認する？` を exact candidate surfaces で開通。non-shi unlexiconed(`編みます`)は backlog
- #1000: non-movement polite future yes/no——`映画を見ますか`/`働きますか` を lexicon-validated pairs(38 verbs)+exact-action matching で開通 ai-chat #1000/id912
'''
assert text.count(old) == 1
handover.write_text(text.replace(old, new))
print('patched docs')
