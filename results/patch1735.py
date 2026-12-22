src = open('memory_server.py').read()
wave = '''    # #1735: experience/count query nouns — のけいけん/なんかい are single-reading
    # unambiguous; per-object keying (#1725) left movement-destination objects uncovered
    # (初詣のけいけんは？ false denial while memory exists — misleading denial class)
    content = content.replace("のけいけん", "の経験")
    content = re.sub("なんかい(?!らな)", "何回", content)  # なんかいらない is softener なんか+いらない, not 何回 (game879)
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1735 applied')
