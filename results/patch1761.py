src = open('memory_server.py').read()
wave = '''    # #1761: personal-care/visit keyed — かみ is 髪/紙/神 triple homophone so bare
    # conversion impossible, but かみきった/かみそめた collocations are unambiguously
    # hair. あそびにきた/まっさーじいった unambiguous. uniform boundaries documented:
    # ははがでんわくれた/はがぬけた/めがねかえた are None in BOTH scripts
    content = content.replace("かみをきった", "髪を切った")
    content = content.replace("かみきった", "髪を切った")
    content = content.replace("かみ切った", "髪を切った")  # きった→切った fires first destroying the hh key — cover both forms
    content = content.replace("かみをそめた", "髪を染めた")
    content = content.replace("かみそめた", "髪を染めた")
    content = content.replace("あそびにきた", "遊びに来た")
    content = content.replace("あそびにくる", "遊びに来る")
    content = content.replace("まっさーじにいった", "マッサージに行った")
    content = content.replace("まっさーじいった", "マッサージに行った")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1761 applied')
