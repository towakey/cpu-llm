import re
src = open('memory_server.py').read()
# critical fix: bare たいた→炊いた corrupts all たたいた(叩いた) inputs — lookbehind guard
old = '    content = content.replace("たいた", "炊いた")'
new = '    content = re.sub(r"(?<!た)たいた", "炊いた", content)'
assert old in src
src = src.replace(old, new, 1)
# keyed reduplication-compound protections must precede the taita line
keyed = '    content = content.replace("ひっぱたいた", "ひっぱ叩いた")\n    content = content.replace("ひっぱたいて", "ひっぱ叩いて")\n'
src = src.replace(new, keyed + new, 1)
wave = '''
    # #1798: mixed-script input covers — katakana-noun + hh-verb real user input class
    content = content.replace("ワクチンうった", "ワクチンを打った")
    content = content.replace("ワクチンをうった", "ワクチンを打った")
    content = content.replace("ドラムたたいた", "ドラムを叩いた")
    content = content.replace("たたいた", "叩いた")
    content = content.replace("たたいて", "叩いて")
    content = content.replace("シブヤいった", "渋谷に行った")
    content = content.replace("コンビニいった", "コンビニに行った")
    content = content.replace("スーパーいった", "スーパーに行った")
    content = content.replace("パソコンつかった", "パソコンを使った")
'''
anchor = new
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave.strip('\n') + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1798 applied')
