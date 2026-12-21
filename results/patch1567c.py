src = open('memory_server.py').read()
old = '''    text = re.sub(r"[０-９]+(?=[月日年時])", lambda m: m.group(0).translate(str.maketrans("０１２３４５６７８９", "0123456789")), text)'''
assert src.count(old) == 1
new = '''    text = re.sub(r"[０-９]+(?=(?:[月日年]|時(?!間)))", lambda m: m.group(0).translate(str.maketrans("０１２３４５６７８９", "0123456789")), text)'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1567c')
