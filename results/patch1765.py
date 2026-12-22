src = open('memory_server.py').read()
wave = '''    # #1765: te-form matrix expansion — kanji parses all these chains natively.
    # collision analysis per verb: きがえて/つくって/あるいて/はたらいて/きいて
    # unambiguous. みて included: the only competing usage is the try-aux 〜てみて
    # where conversion is orthographically nonstandard but meaning-preserving.
    # EXCLUDED with documentation: あらって (洗/争 genuine ambiguity, corruption
    # direction unacceptable), かって (買/勝/飼 triple homophone even in chain form),
    # して (suru-stem, explosively dangerous). chain-end かえった keyed by te/で
    # lookbehind — 却って adverb never follows a te-form
    content = content.replace("きがえて", "着替えて")
    content = content.replace("つくって", "作って")
    content = content.replace("あるいて", "歩いて")
    content = content.replace("はたらいて", "働いて")
    content = content.replace("きいて", "聞いて")
    content = content.replace("みて", "見て")
    content = re.sub(r"([てで])かえった", r"\\g<1>帰った", content)
    content = re.sub(r"([てで])かえる", r"\\g<1>帰る", content)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1765 applied')
