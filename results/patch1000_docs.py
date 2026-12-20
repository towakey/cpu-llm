from pathlib import Path
log = Path('docs/research-log.md')
text = log.read_text()
anchor = '## 2026-12-17 #999: negative polite terminal か(見ませんでしたか)\n'
entry = '''## 2026-12-17 #1000: non-movement polite future yes/no(見ますか/働きますか)

- 問い: #998 residual の non-movement polite future(`映画を見ますか`)を、uncontrolled stemming なしで開通できるか
- 設計: future/activity lexicon が既に対として持つ forms から polite→casual reverse map を導出し、exactly-one-candidate のものだけ採用(non-movement 38 verbs、movement 込み 52)。terminal `ますか` は full parsed verb が map にあるときだけ疑問形へ正規化するので、compound suffix(`思い出します` の末尾 `出します`)で誤開通しない
- retrieval: object query は canonical event を object+`を` で切り、quantity/adjunct を剥がした action で exact equivalence(polite surface または casual+`予定`)を見る。objectless query は existential だが、object event でも exact action を復元して比較するため `形見を思い出す` memory が `出しますか` に overfire しない
- 境界: suru compounds(`確認しますか`)と lexicon 未登録 verbs(`編みますか`/`思い出しますか`)の terminal-か形は honest fallback 維持。habitual 読みは casual nonpast と同じ既存 ambiguous contract。objectless existential は stored object surface をそのまま echo する
- 検証: game1000 fixture(羊毛布/岩塩/形見/版画紙——exact-string pin で collision 回避)、casual write→polite query、polite write→polite/casual query、objectless intransitive、wrong action/object honest denial、compound guard 完通。#998 fixture は `映画を見ますか` が supported になったため negative example を unmapped `編みますか` へ更新。`走る` fixture は後続 cancellation assertion と topic collision したため `働く` へ変更(validation hardening)
- 検証: event suite 1601 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 10ms/query avg 26ms

'''
assert text.count(anchor) == 1
log.write_text(text.replace(anchor, entry + anchor))

handover = Path('docs/handover.md')
text = handover.read_text()
old = '''- #999: negative polite terminal か——`映画を見ませんでしたか` の routing gap を closure(morphology/cross-register matching は既存だった)。casual bare `なかったか` と non-movement polite future は backlog ai-chat #999/id911
- #998: polite future movement yes/no——`明日図書館に行きますか`/`行ってきますか` を closed movement normalization+exact-action equivalence で開通。non-movement polite future は backlog ai-chat #998/id910
'''
new = '''- #1000: non-movement polite future yes/no——`映画を見ますか`/`働きますか` を lexicon-validated pairs(38 verbs)+exact-action matching で開通。suru compounds(`確認しますか`)と lexicon 未登録 verbs は backlog
- #999: negative polite terminal か——`映画を見ませんでしたか` の routing gap を closure(morphology/cross-register matching は既存だった)。casual bare `なかったか` は backlog ai-chat #999/id911
- #998: polite future movement yes/no——`明日図書館に行きますか`/`行ってきますか` を closed movement normalization+exact-action equivalence で開通 ai-chat #998/id910
'''
assert text.count(old) == 1
handover.write_text(text.replace(old, new))
print('patched docs')
