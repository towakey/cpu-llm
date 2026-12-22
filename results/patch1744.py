src = open('memory_server.py').read()
wave = '''    # #1744: いつ wh-query object verbs — `いつみた？` honest-unknown while memory exists
    # (kanji `いつ見た？` echoes). なにみた was keyed in the wh-object wave but いつ forms
    # were not. いつみた never overlaps the try-auxiliary shape (泳いでみた has いでみた)
    for whv_hh, whv_kanji in (
        ("いつみた", "いつ見た"), ("いつたべた", "いつ食べた"), ("いつのんだ", "いつ飲んだ"),
        ("いつよんだ", "いつ読んだ"), ("いつかった", "いつ買った"),
    ):
        content = content.replace(whv_hh, whv_kanji)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1744 applied')
