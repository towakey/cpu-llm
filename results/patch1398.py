from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# vague/era time words — registration-only fix (vague words resolve to None like この前/
# 先日 — surface-prefix retrieval carries them). unregistered they invert catastrophically
# (`昔々を泳いだ`/`若い頃を走った`/`前を少し泳いだ` — same inversion family as #1394-1397)
# or fuse into junk keys (`昔パン`) behind write acks.
# bare 昔 is EXCLUDED (pin lesson: bare-daypart rejection design) — `昔話を読んだ`-class
# compound nouns collide; the unambiguous multi-char forms carry the coverage
old = '"この前", "先日",'
assert old in src, 'anchor missing'
assert '"少し前"' not in src, 'already applied'
src = src.replace(old, '"この前", "少し前", "ちょっと前", "昔々", "むかしむかし", "大昔", "子供の頃", "子どもの頃", "子供のころ", "幼い頃", "若い頃", "学生時代", "学生の頃", "先日",', 1)
p.write_text(src)
print('#1398 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
