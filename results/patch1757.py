src = open('memory_server.py').read()
wave = '''    # #1757: household chores — kanji parses all natively. keyed collocations only:
    # bare さら conversion impossible (さらに adverb collision — fatal). ふとん/ざぶとん
    # unambiguous but kept collocation-keyed for consistency. verbatim surface match
    content = content.replace("ふとんをしいた", "布団を敷いた")
    content = content.replace("ふとんしいた", "布団を敷いた")
    content = content.replace("ざぶとんをしいた", "座布団を敷いた")
    content = content.replace("ざぶとんしいた", "座布団を敷いた")
    content = content.replace("さらをあらった", "皿を洗った")
    content = content.replace("さらあらった", "皿を洗った")
    content = content.replace("ながしそうじした", "流し掃除した")
    content = content.replace("ながし掃除した", "流し掃除した")  # そうじ→掃除 fires first destroying the hh key — cover both forms
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1757 applied')
