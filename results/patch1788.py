src = open('memory_server.py').read()
wave = '''    # #1788: food noun wave — axis-5 covers where upstream conversions (にく→肉 etc)
    # fire inside the food compound first
    content = content.replace("かれー", "カレー")
    content = content.replace("やきにく", "焼肉")
    content = content.replace("やき肉", "焼肉")  # axis-5 cover — にく→肉 fires upstream
    content = content.replace("すきやき", "すき焼き")
    content = content.replace("おこのみやき", "お好み焼き")
    content = content.replace("たこやき", "たこ焼き")
    content = content.replace("ぎょうざ", "餃子")
    content = content.replace("ぱすた", "パスタ")
    content = content.replace("ぴざ", "ピザ")
    content = content.replace("はんばーがー", "ハンバーガー")
'''
marker = '    # #1787: pet conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1788 applied')
