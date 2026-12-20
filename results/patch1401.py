from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
# nostalgic composite anchors (`去年の今ごろ`/`先月の今頃`/`去年のこの時期`) — natural in
# memory storytelling — inverted systematically (`去年の今ごろを泳いだ` nonsense / fused
# keys `今頃パン`). the composite is pattern-shaped, not enumerable: (year/month ref)の +
# 今ごろ/今頃/この時期/同じ頃. resolution stays None like the other vague words — the
# surface-prefix retrieval carries them truthfully (precision claims would be invented)
old = r'|[0-9]+(?:日|週間|ヶ月|年|時間|分)(?:くらい|ぐらい|ほど)前|[一二三四五六七八九十]+(?:日|週間|ヶ月|年|時間|分)(?:くらい|ぐらい|ほど)前|'
assert old in src, 'anchor missing'
assert '今ごろ' not in src.split('EVENT_TIME_PATTERN')[1][:3000], 'already applied'
src = src.replace(old, old + r'(?:(?:去年|一昨年|先月|先々月|今年)の)?(?:今ごろ|今頃|この時期|同じ頃)|', 1)
p.write_text(src)
print('#1401 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
