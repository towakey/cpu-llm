src = open('memory_server.py').read()
# orthography table: まんが/おんがく homophone-free additions
old_t = '    "えいが": "映画", "けーき": "ケーキ", "こうえん": "公園", "がっこう": "学校",'
assert src.count(old_t) == 1
new_t = '    "えいが": "映画", "まんが": "漫画", "おんがく": "音楽", "けーき": "ケーキ", "こうえん": "公園", "がっこう": "学校",'
src = src.replace(old_t, new_t)
# charset-blocked regex: the action-lookahead mechanism is general — extend to the new
# entries so hh drop-wo input (まんがよんだ) reaches the canonical frame
old_r = 'r"(?P<hira>えいが|てがみ)(?=" + _CHARSET_BLOCKED_ORTHOGRAPHY_ACTIONS + r")"'
assert src.count(old_r) == 1
new_r = 'r"(?P<hira>えいが|てがみ|まんが|おんがく)(?=" + _CHARSET_BLOCKED_ORTHOGRAPHY_ACTIONS + r")"'
src = src.replace(old_r, new_r)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('patched1612')
