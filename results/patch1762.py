src = open('memory_server.py').read()
wave = '''    # #1762: えんそく — kanji parses natively, unambiguous noun. compound-modifier
    # forms (あたらしいくつかった) and すいえいならった/ていすとかえってきた are
    # uniform boundaries or documented exclusions — not scope
    content = content.replace("えんそくにいった", "遠足に行った")
    content = content.replace("えんそくいった", "遠足に行った")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1762 applied')
