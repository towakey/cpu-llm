src = open('memory_server.py').read()
anchor = '("あつかった", "暑かった"),'
assert src.count(anchor) == 1
addition = '''("あつかった", "暑かった"), ("たいへんだった", "大変だった"),'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1692 applied')
