from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''^(?P<name>[^は？\\s、。]{1,15})(?:は|って)(?P<value>[^は？。]{1,30}?)(?:だっけ|だったっけ)?(?:です)?(?:か|の)?[?？]$'''
assert src.count(old) == 1
new = '''^(?P<name>[^は？\\s、。]{1,15})(?:は|って)(?P<value>[^は？。]{1,30}?)(?:だったっけ|だっけ|かな|かしら|だよね|よね|でしょう|でしょ|じゃん|っけ)?(?:です)?(?:か|の)?[?？]$'''
src = src.replace(old, new, 1)
p.write_text(src)
print('done')
