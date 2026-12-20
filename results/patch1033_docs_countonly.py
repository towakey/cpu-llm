from pathlib import Path
p=Path('docs/research-log.md')
s=p.read_text()
old='''共有quantity coreのため duration/object counterでも multi-kanji surfaceを拾うが、今回の fixture scopeは occurrence count
'''
new='''quantity coreは count専用の広がりに限定し、duration/length/object counterの multi-kanji は従来どおり未対応に留める
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''- 境界: fullwidth digit quantity(`２０回`)は依然 countとして読めず、object-topic corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` のような複合万表記、multi-date count correction は残る
'''
new='''- 境界: fullwidth digit quantity(`２０回`)は依然 countとして読めず、object-topic corruption/backlog。non-count multi-kanji quantity(`二十時間`/`二十個`/`二十メートル`)は従来どおり split corruption/backlog。negative count quantity、quantity addition/removal、unit conversion、`一万万` のような複合万表記、multi-date count correction は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)

p=Path('docs/handover.md')
s=p.read_text()
old='''duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity は残る
- #1033:'''
new='''duration/count negative quantity、quantity addition/removal、unit conversion、fullwidth digit quantity、non-count multi-kanji quantity corruption は残る
- #1033:'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''full-action/objectless correction、explicit-object、movement/ni-drop も closure。malformed countと0回 positive write は honest fallback。fullwidth digit quantity は残る
'''
new='''full-action/objectless correction、explicit-object、movement/ni-drop も closure。malformed countと0回 positive write は honest fallback。fullwidth digit quantityとnon-count multi-kanji quantity corruption は残る
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('docs count-only patched')
