src = open('memory_server.py').read()
anchor = '    content = content.replace("くすりをかった", "薬を買った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1701: こないだ→この間 time canonicalize — same casual-form class as さきほど→さっき
    # (precedent verified). bare こないだ fused into topic junk (write-ack lying adjacent)
    content = content.replace("こないだ", "この間")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1701 applied')
