from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# `それと` additive comma-less (`それとパンも食べた` — multi-item report, high frequency
# in casual listing) fused into junk keys (`それとパン`) — write-ack lying. the strip list
# already covers it with a comma lookahead; the comma-less form is equally common in
# casual speech and carries no other reading in modern usage — promote to the bare list
old = 'stripped = re.sub(r"^(?:そういえば|ところで|ちなみに|そして|それから|それで|そのあと|その後|実は|本当は|ほんとは|正直|じゃあ|でも|だって|だからこそ|だから|それなら|おかげで|おかげさまで|せいで|ごめん(?=[、，])|あ[、，]|あの[、ー]|えーっと[、]?|えっと[、]?|えーと[、]?|えー[、]?|うーん[、]?|うん[、，]|ええ[、，])[、]?", "", text)'
assert old in src, 'anchor missing'
new = old.replace('|それなら|', '|それなら|それと|')
src = src.replace(old, new, 1)
p.write_text(src)
compile(src, 'memory_server.py', 'exec')
print('#1404 patched')
