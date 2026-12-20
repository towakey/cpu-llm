from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1035: multi-kanji/fullwidth length quantity(二十メートル泳いだ)
'''
entry='''## 2026-12-17 #1036: objectless suru length quantity(20メートル確認した)

- 問い: `20メートル確認した` の quantity-first objectless suru を、`2を0メートル確認した` の digit-object corruption ではなく activity topic `確認` の length quantity memory へ閉じられるか
- 発見: `確認`/`予約` は object verbにも suru nounにもなる dual stemで、positive drop-wo frameが先に `2`/`二`/`２` を object化していた。non-dual `20メートル点検した` は正しく parse/recall できたため、suru frame自体の length quantity coverageは既にあった。negative は surrogate経由で同じ fake objectを作り、negative suru quantity自体は unsupportedなので guardして honest fallbackにすべき corruptionだった。さらに non-dualでも `いや、25メートル点検した` の full-action correction は timeless independent writeを追加し、bare `いや、25メートルだけ` だけが replacementだった
- 設計: count-first dual-suru guardを length quantityへ拡張し、`確認`/`予約` では drop-wo candidateを捨てて既存suru frameへ渡す。`やった` は activity topicを持たないため countと同じく honest fallback。negative drop-wo surrogateにも同じ guardを入れ、unsupported negative length suruを fake objectではなく honest-Noneにする。full-action correctionは suru_event_action_parts を input/target両側で読み、one live target・same topic・same/omitted time・same/omitted adjunct・same action register・両側 length quantity・quantity差ありのときだけ既存 duration_replaced_event_text へ送る。scopeは lengthだけに限定し、duration/counter full-action correctionは開けない
- 検証: game1036 fixture(deepcopy isolation、照準点検は insertion 前 grep 0。確認は fixed stem lexicon nounで static grep 0にできない既存例外)。dual write/exact/bare/recall、multi-kanji/fullwidth write、non-dual/dual/cross-register/explicit-time full-action correction、adjunct input/inheritance、negative casual/polite fallback、objectless やった fallback、malformed length guard、suru parts shapeを pin。event suite 1935 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 14ms/query avg 19ms
- 境界: duration/counter objectless suru(`3時間確認した`)は残る。negative length suru write/correctionは scope未定義のまま honest fallback。wrong-time/wrong-adjunct full-action inputは valid standalone writeになりうる既存contract。ni-drop movement length(`二十メートル測量塔行った`)、non-length multi-kanji/fullwidth quantity、quantity addition/removal、unit conversion、negative count quantityは残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
old='''multi-kanji/fullwidth length quantity は #1035 closure。duration/count negative quantity、quantity addition/removal、unit conversion、non-length fullwidth/multi-kanji quantity corruption は残る
'''
new='''multi-kanji/fullwidth length quantity は #1035 closure、objectless suru length quantity/full-action correction は #1036 closure。duration/count negative quantity、quantity addition/removal、unit conversion、non-length fullwidth/multi-kanji quantity corruption は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
anchor='''- #1035: multi-kanji/fullwidth length quantity——'''
entry='''- #1036: objectless suru length quantity——`20メートル確認した`/`二十メートル確認した` を digit-object corruption ではなく topic `確認` の memory へ開通。`いや、25メートル確認した` の full-action correction も replacement。negative length suruとobjectless `20メートルやった` は honest fallback、duration/counter objectless suru は残る
'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
