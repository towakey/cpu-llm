src = open('memory_server.py').read()
wave = '''    # #1778: household device/verb wave — unambiguous readings
    content = content.replace("えあこん", "エアコン")
    content = content.replace("ひーらー", "ヒーター")
    content = content.replace("すとーぶ", "ストーブ")
    content = content.replace("せんぷうき", "扇風機")
    content = content.replace("どあ", "ドア")
    content = content.replace("おゆ", "お湯")
    content = content.replace("かぎを", "鍵を")  # を-keyed — bare かぎ is substring-risky
    content = content.replace("けした", "消した")
    content = content.replace("けして", "消して")
    content = content.replace("しめた", "閉めた")
    content = content.replace("しめて", "閉めて")
    content = content.replace("わかした", "沸かした")
    content = content.replace("わかして", "沸かして")
'''
marker = '    # #1777: person-noun conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1778 applied')
