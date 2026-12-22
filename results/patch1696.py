src = open('memory_server.py').read()
anchor = '    content = content.replace("はなをあげた", "花をあげた")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1696: かいものいくよてい nonsense corruption closure — unconverted もの inside the
    # plan input hit the object-marking machinery (明日かいをのいく予定 junk write-ack lying).
    # full-string keyed preempt, zero collision
    content = content.replace("かいものいくよてい", "買い物に行く予定")
    content = content.replace("かいものにいくよてい", "買い物に行く予定")
    content = content.replace("かいものいく", "買い物に行く")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1696 applied')
