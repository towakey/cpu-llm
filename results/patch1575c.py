src = open('memory_server.py').read()
old = "(?:再来年|来年|明年|今年|去年|一昨年)の(?:クリスマスイブ|クリスマス|大晦日|元日|元旦|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン)(?:に)?"
cnt = src.count(old)
print('alternation count:', cnt)
src = src.replace(old, "(?:再来年|来年|明年|今年|去年|一昨年)の(?:クリスマスイブ|クリスマス|大晦日|元日|元旦|バレンタインデー|バレンタイン|ホワイトデー|ハロウィン|冬至)(?:に)?")
open('memory_server.py','w').write(src)
print('applied1575c')
