from pathlib import Path
path = Path('docs/research-log.md')
text = path.read_text()
entry = '''## 2026-12-17 #1004: copula-event existence recall(収穫祭あった？)

- 問い: probe backlog だった copula-past event の existence-query cross-frame echo——`昨日忘年会だった` memory が `忘年会あった？` から到達しない問題を小さく開通できるか
- 発見: routing が逆転していた。が付き `収穫祭があった？` は parse に失敗して topic unfiltered enumeration に落ちるため accidental に copula memory を echo できた。一方 casual な が-drop `収穫祭あった？` は正しく `Xがあった` query へ canonicalize されるため、strict matcher が copula memory を除去し honest fallback になっていた。parse が上手くいく方が false denial になる構造
- 設計: write/index を増やさず parts-less matcher に semantic bridge を追加——query canonical が exact `Xがあった/ありました`、stored surface が bare episodic copula `Xだった/でした` のときだけ同一 occurrence/presence と見なす。echo は stored copula surface verbatim、date verification は通常通り stored metadata を使う。negative existence や一般 copula query routing には触れない
- 検証: game1004 fixture(収穫祭/餅つき会——exact-string pin で collision 回避)、timed が-drop/が-full/timeless query が `昨日収穫祭だった。` を echo、wrong-time は honest fallback、同 topic の object action memory(`餅つき会を確認した`)が existence query に overfire しない。direct parse assertion は drop query の canonical `昨日収穫祭があった` と timed/timeless flag を pin
- 検証: event suite 1605 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 13ms
- 境界: exact bare copula のみ——cost/clock/adj/eval を含む copula surface は対象外。`明日Xあった？` のような tense mismatch は parse reject 後に topic unfiltered enumeration へ落ちる pre-existing routing gap で、past copula を echo し得る(今回非悪化、backlog)。が付き existence query が parse されず unfiltered echo になる構造自体、および positive query に対する negative existence contradiction echo の非対称も central routing backlog

'''
marker = '## 2026-12-17 #1003: exact casual inverse future(彫る？/行ってくる？)\n'
assert text.count(marker) == 1
path.write_text(text.replace(marker, entry + marker))

path = Path('docs/handover.md')
text = path.read_text()
old = '- #1003: exact casual inverse future——`彫る？` の compound overreach を止め、`行ってくる？`/fused `算盤買う？` を deterministic inverse+exact topic-action composite で開通。base/compound entailment は exact-action contract 外 ai-chat #1003/id915\n'
new = '- #1004: copula-event existence recall——`昨日収穫祭だった` が `収穫祭あった？` timed/timeless から exact semantic bridge で開通。tense-mismatch unfiltered routing と existence query central routing は backlog\n- #1003: exact casual inverse future——`彫る？` の compound overreach を止め、`行ってくる？`/fused `算盤買う？` を deterministic inverse+exact topic-action composite で開通。base/compound entailment は exact-action contract 外 ai-chat #1003/id915\n'
assert text.count(old) == 1
text = text.replace(old, new)
old = '(c)place-noun bare-copula plan(「日曜は美容院」——noun discrimination 設計級)、(d)copula-past event の existence-query cross-frame echo(「忘年会だった」→「忘年会あった?」)。probe の新規 corruption 発見は停止——coverage 飽和を確認'
new = '(c)place-noun bare-copula plan(「日曜は美容院」——noun discrimination 設計級)。copula-past event existence echo は #1004 で closure。probe の新規 corruption 発見は停止——coverage 飽和を確認'
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('docs patched')
