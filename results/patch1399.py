from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# `昼間`/`夜間` are time nouns built on a daypart morpheme — the same class as the existing
# startswith protections (`昼下がり`/`夜更け`). unprotected, the daypart strip eats 昼/夜
# and the leftover 間 corrupts into a fake object (`昼間泳いだ` → `今日間を泳いだ` nonsense)
# or broken surface (`昼間に泳いだ` → `今日間に泳いだ`) — write-ack lying. protection yields
# the same truthful outcome as 昼下がり: the vague within-day noun stays in the surface
old = '"明け方", "夕暮れ", "日暮れ"))'
assert old in src, 'anchor missing'
assert '"昼間", "夜間"' not in src, 'already applied'
src = src.replace(old, '"明け方", "夕暮れ", "日暮れ", "昼間", "夜間"))', 1)
p.write_text(src)
print('#1399 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
