src = open('memory_server.py').read()
old = r"|(?:[0-9]{4}年)?[0-9]{1,2}月に|[0-9]{1,2}日に|"
assert src.count(old) == 1
# month qualifiers (`12月ごろに`/`12月の初めに`/`12月半ばに`): without extraction the
# residue (`ごろに…`) misparsed into junk topics — write-ack lying. these are vague-month
# references; extraction keeps the surface verbatim-truthful (no exact range claimed)
new = r"|(?:[0-9]{4}年)?[0-9]{1,2}月(?:(?:の)?(?:初め|始め|半ば)|ごろ)?に|[0-9]{1,2}日に|"
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
