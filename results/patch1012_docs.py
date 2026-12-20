from pathlib import Path

log = Path('docs/research-log.md')
text = log.read_text()
entry = '''## 2026-12-17 #1012: compound round-trip transport coverage と particleless nominal cancellation

- 問い: #1010/#1011 residual の `連れて行ってこなかった` compound round-trip transport が本当に未開通かを確認し、残る破綻を閉じられるか
- 発見: explicit object 形は既に generic object parser/matcher でほぼ開通していた——`連れて行ってきた`/`連れて行ってきました`/`連れて行ってこなかった`/`連れて行ってきませんでした` の write、exact/timeless/cross-register query、correction lifecycle が既存 coverage だった。#1010 の「positive frame 自体がない」は誤評価。ただし future plan `明日双子を連れて行ってくる` に対する口語 cancellation `やっぱり明日双子を連れて行ってくるのやめた` だけが残っていた。cancel regex が `のを`/`のは` だけを見るため particleless `のやめた` を逃し、しかも write guard が `のを`/`ことを` だけだったため nonsense topic `やっぱり明日双子` へ write-ack lying していた
- 設計: round-trip transport coverage は fixture で pin し、実装変更は cancellation に限定。EVENT_PLAN_CANCEL_RE の nominalizer に bare `の` を追加し、`XをVるのやめた` を通常の plan cancellation として解決する。write guard 側にも bare `の` cessation/cancellation を追加し、対象 plan がない入力は honest fallback に留めて garbage write を防ぐ。base negative query(`連れて行かなかった？`)は negative scope ambiguity があるため round-trip negative へ reduction しない
- 検証: game1012 fixture(双子/園児/仔犬/迷子/患者/乳児/愛猫/腹話術/野外劇——insertion 前 grep 0)。positive/negative casual/polite round-trip transport が exact/timeless/cross-register query へ echo。positive base query `連れて行った？` は stronger round-trip positive memory へ entailment echo、negative base query は honest fallback。wrong time は honest fallback。bare/full positive correction と negative inverse correctionを index state で pin。future round-trip plan と一般 object plan の `のやめた` cancellation は memory 削除後に `その予定は覚えていません`、repeat cancellation は fallback、garbage key 非生成を pin。既存 `のをやめた` も regression pin
- 検証: event suite 1613 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 7ms/query avg 10ms
- 境界: wo-drop/fused transport(`子供連れて行ってこなかった`)、`持って行ってこなかった`、`連れて来なかった` 表記揺れは residual。particleless cancellation は `XをVるのやめた` の object frameのみで、movement/suru/intransitive nominal cancel の bare の化は未展開

'''
marker = '## 2026-12-17 #1011: transport negative movement(連れて行かなかった/連れてこなかった)\n'
assert text.count(marker) == 1
text = text.replace(marker, entry + marker, 1)
log.write_text(text)

hand = Path('docs/handover.md')
text = hand.read_text()
old = '- backlog: compound round-trip transport(`連れて行ってこなかった`)と wo-drop transport negative(`子供連れて行かなかった`)は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
new = '- backlog: wo-drop/fused transport negative(`子供連れて行かなかった`/`連れて行ってこなかった`)と `持って` transport variants は残る。`映画ばかり見た` の topic 融合も同種 marginal。activity noun/object-purpose ambiguity の closed guard 外 residual と potential past(`見れた`/`泳げた`)honest-None coverage は残る\n'
assert text.count(old) == 1
text = text.replace(old, new, 1)
old = '- #1011: transport negative——`連れて行かなかった` 開通。`連れて行く` compound の `行き` stem 二重 index corruption と correction lifecycle も closure ai-chat #1011/id923\n'
new = '- #1012: compound round-trip transport coverage pin——explicit `連れて行ってきた/こなかった` は既存開通を fixture 化。particleless nominal cancellation(`XをVるのやめた`)の stale plan/write-ack lying を closure\n' + old
assert text.count(old) == 1
text = text.replace(old, new, 1)
hand.write_text(text)
print('docs patched')
