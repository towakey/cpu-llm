src = open('memory_server.py').read()
wave = '''    # #1799: polite-negative normalizers — map onto already-parseable plain negatives
    content = content.replace("ねむれませんでした", "眠れなかった")
    content = content.replace("ねむれませんで", "眠れなくて")
    content = content.replace("つかれませんでした", "疲れなかった")
'''
anchor = '    content = content.replace("ひっぱたいて", "ひっぱ叩いて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1799 applied')
