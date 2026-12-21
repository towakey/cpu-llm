src = open('memory_server.py').read()
old = "(?:去年|今年|来年)の(?:春|夏|秋|冬)(?:に)?"
assert src.count(old) == 1
src = src.replace(old, "(?:去年|今年|来年)の(?:春|夏|秋|冬(?!至))(?:に)?")
open('memory_server.py','w').write(src)
print('applied1575b')
