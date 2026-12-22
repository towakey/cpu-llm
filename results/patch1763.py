src = open('memory_server.py').read()
wave = '''    # #1763: te-chain partial coverage — kanji parses ご飯食べて寝た verbatim, hh None.
    # ねた is 寝た/ネタ ambiguous in isolation but the たべてねた chain is unambiguously
    # sleep. あさごはんぬいた needs both-form cover: あさごはん→朝ご飯 fires first
    # destroying the hh key (axis 5), so key the post-conversion form too
    content = content.replace("たべてねた", "食べて寝た")
    content = content.replace("あさごはんぬいた", "朝ご飯を抜いた")
    content = content.replace("朝ご飯ぬいた", "朝ご飯を抜いた")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1763 applied')
