src = open('memory_server.py').read()
old = '''    text = strip_trailing_noise(content.strip())
    text = re.sub(r"[ 　]+", "", text)'''
assert src.count(old) == 1
new = '''    text = strip_trailing_noise(content.strip())
    text = re.sub(r"[ 　]+", "", text)
    # full-width digits (１２月２５日) never parse as time — the date fuses into the topic and
    # the surface scrambles (write-ack lying). digit identity is script-independent so the
    # translation is meaning-preserving
    text = text.translate(str.maketrans("０１２３４５６７８９", "0123456789"))'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1567')
