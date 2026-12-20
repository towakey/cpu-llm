from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''MOVEMENT_NEGATIVE_TO_POSITIVE = {
    "行かなかった": "行った", "行きませんでした": "行きました",
'''
new='''MOVEMENT_NEGATIVE_TO_POSITIVE = {
    "行ってこなかった": "行ってきた", "行ってきませんでした": "行ってきました",
    "行かなかった": "行った", "行きませんでした": "行きました",
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('patched')
