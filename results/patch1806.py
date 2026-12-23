src = open('memory_server.py').read()
wave = '''
    content = content.replace("およげた", "泳げた")
    content = content.replace("およげて", "泳げて")
    content = content.replace("はしれた", "走れた")
    content = content.replace("はしれて", "走れて")
    content = content.replace("よめた", "読めた")
    content = content.replace("よめて", "読めて")
    content = content.replace("はなせた", "話せた")
    content = content.replace("はなせて", "話せて")
    content = content.replace("のめた", "飲めた")
    content = content.replace("のめて", "飲めて")
    content = content.replace("あそべた", "遊べた")
    content = content.replace("あそべて", "遊べて")
    content = content.replace("つくれた", "作れた")
    content = content.replace("つくれて", "作れて")
    content = content.replace("あやまった", "謝った")
    content = content.replace("あやまって", "謝って")
    content = content.replace("たのまれた", "頼まれた")
    content = content.replace("たのまれて", "頼まれて")
'''
anchor = '    content = content.replace("をかわなかった", "を買わなかった")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1806 applied')
