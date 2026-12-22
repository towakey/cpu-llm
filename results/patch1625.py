# #1625: composite time-word fusion long tail — 年明け/週明け/年度末/年度末ごろ fuse
# into junk topics (`年明け映画` — write-ack lying). all are unambiguously temporal in
# leading position (compound-object readings like 週明け旅行 are marginal); verbatim
# no-range registration, same design as #1623/#1624
src = open('memory_server.py').read()
old1 = '"月末ごろ", "月末頃", "月初ごろ", "月初頃", "週末ごろ", "週末頃", "先週末ごろ", "来週末ごろ", "今週末ごろ", "年末ごろ", "年始ごろ", "年末頃",'
new1 = '"月末ごろ", "月末頃", "月初ごろ", "月初頃", "週末ごろ", "週末頃", "先週末ごろ", "来週末ごろ", "今週末ごろ", "年末ごろ", "年始ごろ", "年末頃", "年度末ごろ", "年度末", "年明け", "週明け",'
assert src.count(old1) == 1, 'anchor1 ' + str(src.count(old1))
src = src.replace(old1, new1, 1)
open('memory_server.py','w').write(src)
print('applied')
