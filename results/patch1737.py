src = open('memory_server.py').read()
wave = '''    # #1737: passive scold/praise — 叱られた/褒められた are common daily events;
    # kanji parses natively, hh gaps. single-reading unambiguous passive forms
    for pas_hh, pas_kanji in (
        ("にしかられた", "に叱られた"), ("にほめられた", "に褒められた"),
        ("にしかられなかった", "に叱られなかった"), ("にほめられなかった", "に褒められなかった"),
    ):
        content = content.replace(pas_hh, pas_kanji)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1737 applied')
