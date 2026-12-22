# #1624: composite month-position fusion closure wave 2 — 半ば/初め composites fuse
# residue into junk topics (`今月半ば`→`半ば映画`, `今月初め`→`初め映画` — write-ack
# lying). same verbatim-no-range design as #1623: the qualifier forces a time reading
# so no compound-object ambiguity exists for the composite forms; bare 月頭/月初め stay
# rejected/fused per the pinned ambiguity philosophy (extended reject for bare forms)
src = open('memory_server.py').read()

old1 = '"先週末", "先週", "先月末", "先月", "去年", "今年", "来年", "最近", "一昨日", "明日", "明後日", "来週末", "来週", "来月末", "来月", "今週末", "今週", "今月末", "今月", "再来週", "再来月", "先々月")'
new1 = '"先週末", "先週", "先月半ば", "先月初め", "先月末", "先月", "去年", "今年", "来年", "最近", "一昨日", "明日", "明後日", "来週末", "来週", "来月半ば", "来月初め", "来月末", "来月", "今週末", "今週", "今月半ば", "今月初め", "今月末", "今月", "再来週", "再来月", "先々月")'
assert src.count(old1) == 1, 'anchor1 ' + str(src.count(old1))
src = src.replace(old1, new1, 1)

# extend the bare reject to 月頭/月初め — same compound-object ambiguity class
old2 = '    if re.match(r"^(?:月末|月初|年度末)(?![に、はごの]|頃)", normalized):'
new2 = '    if re.match(r"^(?:月末|月初|年度末|月頭|月初め)(?![に、はごの]|頃)", normalized):'
assert src.count(old2) == 1, 'anchor2 ' + str(src.count(old2))
src = src.replace(old2, new2, 1)
open('memory_server.py','w').write(src)
print('applied')
