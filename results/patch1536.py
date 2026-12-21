src = open('memory_server.py').read()
old = r"|(?:[0-9]{4}年)?[0-9]{1,2}月(?:(?:の)?(?:初め|始め|半ば)|ごろ)?に|[0-9]{1,2}日に|"
assert src.count(old) == 1
# residue-probe completion (pin lesson: probe month+every-suffix after registration):
# すぎ/過ぎ/頃 also corrupted into junk topics, and month-specified 月末ごろ/月初ごろ fused
new = r"|(?:[0-9]{4}年)?[0-9]{1,2}月(?:(?:の)?(?:初め|始め|半ば)|ごろ|頃|すぎ|過ぎ|末(?:ごろ|頃)?|初(?:ごろ|頃)?)?に|[0-9]{1,2}日に|"
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
