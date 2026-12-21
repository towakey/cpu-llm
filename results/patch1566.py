src = open('memory_server.py').read()
old = '''    reduplicated = re.search(r"((?:[^。？]{1,4}?)(?:た|ました))\\1(?:の)?。?$", normalized)'''
assert src.count(old) == 1
new = '''    # だ-ending euphony (泳いだ/遊んだ/読んだ/死んだ) is the same duplication typo class
    reduplicated = re.search(r"((?:[^。？]{1,4}?)(?:た|だ|ました))\\1(?:の)?。?$", normalized)'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1566')
