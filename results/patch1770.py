src = open('memory_server.py').read()
wave = '''    # #1770: digit+unit+まえ family — same inversion corruption class as #1769.
    # `3じかんまえ` inverted to `まえ鍋を3時間食べた` (duration-vs-offset semantic
    # corruption). units unambiguous in digit-anchored temporal context
    content = re.sub(r"([0-9０-９]+)じかんまえ", r"\\g<1>時間前", content)
    content = re.sub(r"([0-9０-９]+)時間まえ", r"\\g<1>時間前", content)  # cover post-conversion form
    content = re.sub(r"([0-9０-９]+)しゅうかんまえ", r"\\g<1>週間前", content)
    content = re.sub(r"([0-9０-９]+)かげつまえ", r"\\g<1>か月前", content)
    content = re.sub(r"([0-9０-９]+)ねんまえ", r"\\g<1>年前", content)
'''
marker = '    # #1769: digit+にちまえ time expression'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1770 applied')
