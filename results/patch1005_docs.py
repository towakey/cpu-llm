from pathlib import Path
path = Path('docs/research-log.md')
text = path.read_text()
entry = '''## 2026-12-17 #1005: strict-future/past query routing(明日飲んだ？)

- 問い: #1004 で可視化された tense-mismatch routing——`明日収穫祭あった？` が past copula memory を echo するのを止められるか
- 発見: structured positive parser 自体は write parser の future/past reject を通じて正しく `None` を返していた。しかし routing が2段で reject を無効化していた——(1) `parse_temporal_experience_query` が先頭時間を strip してから casual query parser へ委譲、(2) casual parser の generic fallback が indexed topic を抽出して unfiltered enumeration に落ちる。結果として「parse不能な未対応形」の救済路が「意味的に reject された形」まで救済し、stored date が query time と矛盾する memory を echo していた
- 設計: strict-future lead + past terminal を検出する shared predicate を追加し、時間 strip の前と generic casual parse の前の両方で即時 `None` にする。reject を sticky にするだけで retrieval matcher や write coverage は変更しない。`今日` と bare weekday は past-tense direction を持ち得るため対象外。`明日用の/明日の` は adnominal use なので guard しない
- 検証: game1005 fixture(焙じ茶/干し柿——exact-string pin で collision 回避)。wo/full、wo-drop、polite、っけ、negative mismatch が all honest fallback、valid past positive/negative query は verbatim echo、helper は かな/読んだ/泳いだ terminal と nonpast/今日/weekday/past guard-negative を pin。event suite 1606 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 10ms
- 境界: leading strict-future + explicit past terminal のみ。`来年` は existing future-time classifier が日付化できず strict-future 扱いしない residual。逆方向(`昨日Xを見る？`)は future-plan query routing 側の別問題。`明日用のX` を purpose semantics として書く coverage は依然未対応で、guard を外してもその意味の exact retrieval はできない

'''
marker = '## 2026-12-17 #1004: copula-event existence recall(収穫祭あった？)\n'
assert text.count(marker) == 1
path.write_text(text.replace(marker, entry + marker))

path = Path('docs/handover.md')
text = path.read_text()
old = '- #1004: copula-event existence recall——`昨日収穫祭だった` が `収穫祭あった？` timed/timeless から exact semantic bridge で開通。tense-mismatch unfiltered routing と existence query central routing は backlog ai-chat #1004/id916\n'
new = '- #1005: strict-future/past query routing——`明日飲んだ？` 系の reject が time-strip/generic topic fallback で bypass され past memory を echo していた構造を closure。`来年` classification と逆方向 tense mismatch は backlog\n- #1004: copula-event existence recall——`昨日収穫祭だった` が `収穫祭あった？` timed/timeless から exact semantic bridge で開通。existence query central routing は backlog ai-chat #1004/id916\n'
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('docs patched')
