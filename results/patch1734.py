src = open('memory_server.py').read()
wave = '''    # #1734: emotion/movement/cold parity — kanji parses these natively, hh gaps:
    # よろこんだ/でかける/かぜひいた. all single-reading unambiguous keyed forms
    for h1734, k1734 in (
        ("よろこんで", "喜んで"), ("よろこんだ", "喜んだ"), ("よろこぶ", "喜ぶ"),
        ("よろこばなかった", "喜ばなかった"), ("よろこばない", "喜ばない"),
        ("でかけなかった", "出かけなかった"), ("でかけない", "出かけない"),
        ("でかけた", "出かけた"), ("でかける", "出かける"),
        ("かぜをひかなかった", "風邪をひかなかった"), ("かぜひかなかった", "風邪をひかなかった"),
        ("かぜをひいた", "風邪をひいた"), ("かぜひいた", "風邪をひいた"),
        ("かぜをひく", "風邪をひく"), ("かぜひく", "風邪をひく"),
    ):
        content = content.replace(h1734, k1734)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1734 applied')
