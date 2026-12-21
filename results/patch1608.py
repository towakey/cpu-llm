import re
src = open('memory_server.py').read()
anchor = '    text = text.replace("よてい", "予定")'
assert src.count(anchor) == 1, src.count(anchor)
# unambiguous emotion/state adjective canonicalize — reading-preserving, length-sorted
adj_pairs = [
    ("ねむかった", "眠かった"), ("うれしかった", "嬉しかった"), ("かなしかった", "悲しかった"),
    ("さびしかった", "寂しかった"), ("たのしかった", "楽しかった"), ("おいしかった", "美味しかった"),
    ("こわかった", "怖かった"), ("さむかった", "寒かった"),
    ("ねむい", "眠い"), ("うれしい", "嬉しい"), ("かなしい", "悲しい"), ("さびしい", "寂しい"),
    ("たのしい", "楽しい"), ("おいしい", "美味しい"), ("こわい", "怖い"), ("さむい", "寒い"),
]
adj_pairs.sort(key=lambda p: len(p[0]), reverse=True)
lines = [anchor, '    # unambiguous emotion/state adjectives — hh input reaches kanji-registered state frame']
for h, k in adj_pairs:
    lines.append(f'    text = text.replace("{h}", "{k}")')
src = src.replace(anchor, '\n'.join(lines))
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('patched1608', len(adj_pairs))
