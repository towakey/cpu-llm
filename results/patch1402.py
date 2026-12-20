from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# `年末年始に帰った` — the bare-holiday strip consumed only 年末 (lookahead passes because
# 年始 is not に/は/、) leaving `年始に帰った` — the surface silently loses half the time
# frame (write-ack lying by omission). 年末年始 is a fixed compound holiday frame — as a
# longest-first alternation entry the に-form is blocked by the existing lookahead and
# parses verbatim like `連休に泳いだ`, while bare `年末年始泳いだ` strips whole
old = '(?P<hw>ゴールデンウィーク|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW)'
assert old in src, 'anchor missing'
assert '年末年始' not in src, 'already applied'
src = src.replace(old, '(?P<hw>ゴールデンウィーク|年末年始|クリスマス|夏休み|冬休み|春休み|誕生日|正月|連休|年始|年末|お盆|GW)', 1)
p.write_text(src)
print('#1402 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
