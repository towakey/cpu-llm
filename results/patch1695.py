src = open('memory_server.py').read()
anchor = '    content = content.replace("としこしそばたべた", "年越しそばを食べた")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1695: はなあげた junk topic な closure — leading-は strip family instance,
    # phrase-keyed preempt (whack-a-mole per docs, root machinery is the deep arc)
    content = content.replace("はなあげた", "花をあげた")
    content = content.replace("はなをあげた", "花をあげた")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1695 applied')
