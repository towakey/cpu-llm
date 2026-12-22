src = open('memory_server.py').read()
# bare positive + movement negative conversions — same end-of-block position as #1728
import re
m = re.search(r'(    # NOTE: み-negative bare conversions deliberately EXCLUDED.+?\n(?:.+\n)*?)    return content\n', src)
assert m, 'bare-negative block end not found'
wave = '''    # #1732: bare positive たべ/のむ + movement negative — objectless correction inputs
    # (`いや、たべた` polarity flips) and plan cancellation (`やっぱりいかない`).
    # み positive forms deliberately EXCLUDED: 泳いでみた/みる try-form auxiliary collision
    # (game1413 pin — the try-aux is conventionally hiragana and the strip machinery keys
    # on it). たべ/のむ have no auxiliary usage. いかない is unambiguously 行かない
    for bare_hh, bare_kanji in (
        ("たべた", "食べた"), ("たべる", "食べる"),
        ("のんだ", "飲んだ"), ("のむ", "飲む"),
        ("いかなかった", "行かなかった"), ("いかない", "行かない"),
    ):
        content = content.replace(bare_hh, bare_kanji)
'''
src = src[:m.end()-len('    return content\n')] + wave + src[m.end()-len('    return content\n'):]
open('memory_server.py','w').write(src)
print('patch1732 applied')
