src = open('memory_server.py').read()
wave = '''    # #1764: te-chain hh parity — kanji parses essentially ALL common te-chains verbatim
    # (matrix-probed: 食べて寝た/見て帰った/読んで寝た/泳いで帰った etc), so the documented
    # "te-chain uniform design arc" was substantially wrong — this is a LARGE parity scope,
    # not marginal. bare te-form conversions for unambiguous verbs only: たべて/のんで/
    # よんで have no competing readings. みて excluded — try-aux collision risk. chain-end
    # ねた keyed by preceding te-form (て/で lookbehind): ネタ-as-noun never follows て
    content = content.replace("たべて", "食べて")
    content = content.replace("のんで", "飲んで")
    content = content.replace("よんで", "読んで")
    content = re.sub(r"([てで])ねた", r"\\g<1>寝た", content)
    content = re.sub(r"([てで])ねる", r"\\g<1>寝る", content)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1764 applied')
