src = open('memory_server.py').read()
wave = '''    # #1780: verb orthography wave — unambiguous readings; もった needs い-lookahead
    # guard against もったいない corruption
    content = content.replace("わすれた", "忘れた")
    content = content.replace("わすれて", "忘れて")
    content = content.replace("おりた", "降りた")
    content = content.replace("おりて", "降りて")
    content = content.replace("とめた", "止めた")
    content = content.replace("とめて", "止めて")
    content = re.sub(r"(?<!積)もった(?!い)", "持った", content)
    content = re.sub(r"(?<!積)もって(?!い)", "持って", content)
    content = content.replace("めざまし", "目覚まし")
'''
marker = '    # #1779: はいって→入って te-form'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1780 applied')
