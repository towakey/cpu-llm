src = open('memory_server.py').read()
# the pain wave keyed `あたまいたかった`→`頭痛かった` — but 頭痛 is a noun, so
# `頭痛かった` is invalid inflection and mismatches the kanji canonical `頭が痛かった`
# (topic 頭). junk-surface write-ack lying — converge to the kanji canonical
old_loop = '("おなかがいたかった", "お腹が痛かった"), ("おなかがいたい", "お腹が痛い"), ("おなかいたかった", "お腹が痛かった"), ("おなかいたい", "お腹が痛い"), ("あたまがいたかった", "頭痛かった"), ("あたまがいたい", "頭痛い"), ("あたまいたかった", "頭痛かった"), ("あたまいたい", "頭痛い")'
new_loop = '("おなかがいたかった", "お腹が痛かった"), ("おなかがいたい", "お腹が痛い"), ("おなかいたかった", "お腹が痛かった"), ("おなかいたい", "お腹が痛い"), ("あたまがいたかった", "頭が痛かった"), ("あたまがいたい", "頭が痛い"), ("あたまいたかった", "頭が痛かった"), ("あたまいたい", "頭が痛い")'
assert src.count(old_loop) == 1
src = src.replace(old_loop, new_loop, 1)
old2 = '    content = content.replace("あたまいたかった", "頭痛かった")'
assert src.count(old2) == 1
src = src.replace(old2, '    content = content.replace("あたまいたかった", "頭が痛かった")', 1)
open('memory_server.py','w').write(src)
print('patch1687 applied')
