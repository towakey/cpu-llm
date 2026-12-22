src = open('memory_server.py').read()
# #1740: terminal-match corruption — pre-existing guards defeated by ordering:
# ①`はきけがした` guard existed but AFTER the bare けがした conversion (never fires)
# ②`のみちゃった`→`飲みちゃった` tuple entry after みちゃった (never fires) AND its output
#   contains みちゃった which then converts — chained corruption 飲見ちゃった.
# fix: move guard before bare conversion; retarget to standard spelling 飲んじゃった
line_hakike = '    content = content.replace("はきけがした", "吐き気がした")\n'
assert line_hakike in src
src = src.replace(line_hakike, '', 1)
anchor = '    content = content.replace("あしにけがした", "足に怪我した")\n'
assert anchor in src
src = src.replace(anchor, line_hakike + anchor, 1)
old_tuple = '("みちゃった", "見ちゃった"), ("たべちゃった", "食べちゃった"), ("のみちゃった", "飲みちゃった"),'
assert old_tuple in src
src = src.replace(old_tuple, '("のみちゃった", "飲んじゃった"), ("たべちゃった", "食べちゃった"), ("みちゃった", "見ちゃった"),', 1)
open('memory_server.py','w').write(src)
print('patch1740 applied')
