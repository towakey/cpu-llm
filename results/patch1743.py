src = open('memory_server.py').read()
wave = '''    # #1743: bare passive query forms + hobby parity — keyed にしかられた required the
    # particle but bare queries drop it (しかられた？ honest-unknown while memory exists).
    # どうがみた/えをかいた: 描く is unambiguous in 絵をframe, 動画を見た kanji parses natively
    for h1743, k1743 in (
        ("しかられなかった", "叱られなかった"), ("しかられた", "叱られた"),
        ("ほめられなかった", "褒められなかった"), ("ほめられた", "褒められた"),
        ("どうがをみた", "動画を見た"), ("どうがみた", "動画を見た"),
        ("えをかいた", "絵を描いた"),
    ):
        content = content.replace(h1743, k1743)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1743 applied')
