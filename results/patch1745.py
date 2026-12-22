src = open('memory_server.py').read()
wave = '''    # #1745: やすみなかった noun-existence — hh parsed as verb-negative garbage
    # (`やすをみなかった` junk topic, write-ack lying) while kanji `休みなかった` correctly
    # parses as noun-existence 休みがなかった. conversion targets the kanji surface verbatim
    # so the write machinery reinterprets exactly like the kanji input — no strengthening
    content = content.replace("やすみなかった", "休みなかった")
    content = content.replace("やすみない", "休みない")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1745 applied')
