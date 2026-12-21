src = open('memory_server.py').read()
old = '''    "こたつ", "ふとん", "いす", "まくら", "うみ", "まち", "かわ", "うち", "へや", "やま",
    "はま", "もり", "つくえ", "ゆか", "おふろ",'''
assert src.count(old) == 1
new = '''    "こたつ", "ふとん", "いす", "まくら", "うみ", "まち", "かわ", "うち", "へや", "やま",
    "はま", "もり", "つくえ", "ゆか", "おふろ", "そと", "なか", "いえ", "みせ", "じむしょ",
    "すなば",'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1577b')
