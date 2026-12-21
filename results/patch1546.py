src = open('memory_server.py').read()
import re
# DAYS_UNTIL_QUERY_RE targets lack 元日/元旦 — countdown asymmetric vs other fixed holidays
count = src.count("バレンタイン|ホワイトデー|大晦日|お正月|正月")
print('target occurrences:', count)
src = src.replace("バレンタイン|ホワイトデー|大晦日|お正月|正月", "バレンタイン|ホワイトデー|大晦日|元日|元旦|お正月|正月")
open('memory_server.py','w').write(src)
print('applied')
