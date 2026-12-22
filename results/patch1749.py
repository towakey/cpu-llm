src = open('memory_server.py').read()
wave = '''    # #1749: quantity noun hh parity — はんぶん hit leading-は strip misrecognition
    # (junk topic んぶん surface mutation write-ack lying; kanji 半分 parses natively).
    # ぜんぶ stored verbatim honest but conversion unifies cross-script echo with the
    # 全部 kanji input form. both unambiguous readings
    content = content.replace("はんぶん", "半分")
    content = content.replace("ぜんぶ", "全部")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1749 applied')
