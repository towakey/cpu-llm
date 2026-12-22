src = open('memory_server.py').read()
wave = '''    # #1756: weather family remainder — たいふう/にじ/すずしかった hh parity gaps,
    # kanji parses all natively. かぜつよかった is None in BOTH scripts (uniform
    # boundary, documented). unambiguous readings, verbatim surface preservation
    content = content.replace("たいふうきた", "台風来た")
    content = content.replace("たいふうがきた", "台風が来た")
    content = content.replace("にじがでた", "虹が出た")
    content = content.replace("すずしかった", "涼しかった")
    content = content.replace("すずしい", "涼しい")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1756 applied')
