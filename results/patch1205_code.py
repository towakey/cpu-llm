from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''一生懸命|精一杯|目一杯|ガンガン|死ぬほど|半端なく'''
assert s.count(old)==1
s=s.replace(old,'''一生懸命|精一杯|目一杯|ガンガン|死ぬほど|半端なく|ふらふら|うろうろ|のそのそ|まったり|てくてく|ふらっと|ふらり''',1)
p.write_text(s)
print('code1205 applied')
