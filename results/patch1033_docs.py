from pathlib import Path
p=Path('docs/handover.md')
s=p.read_text()
old='''objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1032:'''
new='''objectless count+する/やった correction/standalone corruption は #1030-#1031 closure、time/adjunct付き objectless count correction は #1032 closure、multi-kanji count は #1033 closure。duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1033: multi-kanji count——`二十回走った`/`百回確認した` を correct count metadata 付き memory へ開通。full-action/objectless correction、explicit-object、movement/ni-drop も closure。malformed countと0回 positive write は honest fallback。fullwidth digit quantity は残る
- #1032:'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/research-log.md')
s=p.read_text()
anchor='''## 2026-12-17 #1032: time/adjunct objectless count correction(いや、昨日5回した)
'''
entry='''## 2026-12-17 #1033: multi-kanji occurrence count(二十回走った)

- 問い: `二十回走った`/`百回確認した` の multi-kanji count を、`二を十回走った` のような split corruption ではなく count semantics に乗せられるか
- 発見: numeric quantity core の漢数字が1文字だけだったため、`二十回` は leading quantity として読めず drop-wo/object frame が先頭 digit と残りを分けていた。probeでは `二十回走った`→`二を十回走った`、`二十回やった`→`二を十回やった`。正しい canonical を入れた場合の count rendering/correction 自体は既存設計に乗せられたが、count extraction/rendering regex も single-kanji のままだと `昨日二走った` という broken surface になった
- 設計: positional kanji numeral parser(十/百/千/万、digit/unit順序を検査)を追加し、quantity core、count extraction、count correction regex、ni-drop movement extraction、count-first drop-wo guardを同じ数値域へ揃えた。surfaceは従来contract通り保持し、count metadataがauthoritativeなので query renderingは算用数字(`昨日20回走った。`)になる。`十十` のような malformed count と `0回` positive occurrence writeは write-discourse gateで honest fallback。共有quantity coreのため duration/object counterでも multi-kanji surfaceを拾うが、今回の fixture scopeは occurrence count
- 検証: game1033 fixture(deepcopy isolation、査収票/測量暗記/測距館は insertion 前 grep 0)。intransitive write/exact/recall、suru objectless+full-action correction、explicit-object、movement explicit/ni-drop、standalone count-first やった guard、negative count honest fallback、malformed/zero guard、parser値(二十/十二/三百二十五/一万二千三百四十五)を pin。event suite 1932 bool false 0、correction 221 false 0、count 124 false 0、realworld 82/82、crowding 20/20+7/7、weekmonth 27 false 0、reliability ALL PASSED、memory scaling 49/49、CPU write avg 6ms/query avg 11ms
- 境界: fullwidth digit quantity(`２０回`)は依然 countとして読めず、object-topic corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` のような複合万表記、multi-date count correction は残る

'''
assert s.count(anchor)==1
s=s.replace(anchor,entry+anchor,1)
p.write_text(s)
print('docs patched')
