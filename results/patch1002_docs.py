from pathlib import Path
path = Path('docs/research-log.md')
text = path.read_text()
entry = '''## 2026-12-17 #1002: generalized polite future(編みますか/比べますか)

- 問い: #1001 residual の non-shi unlexiconed verbs(`編みますか`)を、また lexicon を増やさずに開通できるか。explicit-？形では既に false denial(`編む予定` memory に `編みます？` が「覚えていません」)が出ていた
- 発見: #1000 の lexicon-validated map は初期 safety gate としては有効だったが、retrieval が既に exact candidate surfaces なら lexicon は不要——polite masu 形から取り得る dictionary forms を両方生成し、実際に stored された exact surface だけに到達すれば、unknown verb の stem substring より危険が小さい
- 設計: `Xます` から ichidan 候補 `Xる` と godan 候補(い/き/ぎ/ち/に/び/み/り→う/く/ぐ/つ/ぬ/ぶ/む/る)を生成する。両 valid な稀な ambiguity(例: written-only `降ります` の `降りる/降る`)は object/time context と stored exact surface で分かれ、片方しか書かれていなければその surface だけへ到達する。`します/あります/います/やります` standalone は vague/existence contract を守って reject。shi stem の `確認しる` 型は現代標準語では成立しないため direct candidate を作らず、#1001 の `Xする/Xす` だけを見る
- 検証: game1002 fixture(葛布/柘植板/野草茶——exact-string pin で collision 回避)、godan `編む`→`編みますか`、ichidan `比べる`→`比べますか`、exact polite `彫ります`、compound guard `編み直しますか` が base `編む` memory に overfire せず、write 後は exact echo、wrong action honest denial 完通。#998/#1000/#1001 fixture は `編みますか` supported へ expectation 更新
- 検証: event suite 1603 bool false 0、correction 202 false 0、count 115 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 22 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: inverse casual query(`彫る？`)の非suru側は既存 stem fallback を残しており、polite compound memory への overreach は別 backlog。irregular honorifics(`おっしゃいます`→`おっしゃる` 等)の casual memory 逆変換は未対応だが exact polite memory には到達する。非標準 surface(例: `編みる`)をユーザーが書いた場合は candidate exact match し得る——write が受け入れた surface の echo なので破壊的 corruption ではないが、standard-form validation は別問題

'''
marker = '## 2026-12-17 #1001: suru/godan-shi polite future(確認しますか/見直しますか)\n'
assert text.count(marker) == 1
path.write_text(text.replace(marker, entry + marker))

path = Path('docs/handover.md')
text = path.read_text()
old = '- #1001: suru/godan-shi polite future——`確認しますか`/`製図しますか`/`見直しますか` と inverse `確認する？` を exact candidate surfaces で開通。non-shi unlexiconed(`編みます`)は backlog ai-chat #1001/id913\n'
new = '- #1002: generalized polite future——`編みますか`/`比べますか` 等の regular godan/ichidan terminal-か形を exact candidate surfaces で開通。inverse casual stem overreach と irregular honorific casual inverse は backlog\n- #1001: suru/godan-shi polite future——`確認しますか`/`製図しますか`/`見直しますか` と inverse `確認する？` を exact candidate surfaces で開通 ai-chat #1001/id913\n'
assert text.count(old) == 1
path.write_text(text.replace(old, new))
print('docs patched')
