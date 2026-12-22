src = open('memory_server.py').read()
wave = '''    # #1766: te-form batch 2 — うたって/はしって/はなして full-form keyed unambiguous.
    # べんきょう noun bare conversion (unambiguous) — して stays unconverted by design
    # but kanji machinery parses 勉強して寝た natively once the noun converts.
    # ないた excluded: 泣/鳴 genuine ambiguity
    content = content.replace("うたって", "歌って")
    content = content.replace("はしって", "走って")
    content = content.replace("はなして", "話して")
    content = content.replace("べんきょう", "勉強")
    content = re.sub(r"([てで])わらった", r"\g<1>笑った", content)  # chain-end lookbehind keyed
    import re as _re1766
    content = _re1766.sub(r"([てで])わらった", r"\g<1>笑った", content)  # chain-end lookbehind keyed
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1766 applied')
