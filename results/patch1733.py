src = open('memory_server.py').read()
wave = '''    # #1733: correction-input forms — quantity correction `いや、2じかん` and companion
    # correction `いや、ははと` parity. じかん/はは/ちち are single-reading unambiguous.
    # keyed on particle-attached forms to avoid ははは laughter-style collisions
    content = content.replace("じかんはん", "時間半")
    content = content.replace("じかん", "時間")
    for person_hh, person_kanji in (("ははと", "母と"), ("ちちと", "父と"), ("ははに", "母に"), ("ちちに", "父に")):
        content = content.replace(person_hh, person_kanji)
'''
marker = '''    # #1732: bare positive たべ/のむ + movement negative'''
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1733 applied')
