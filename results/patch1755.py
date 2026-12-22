src = open('memory_server.py').read()
wave = '''    # #1755: travel destinations — うみ/やま keyed. kanji parses both natively.
    # bare うみ conversion risky (substring of rare compounds); collocation keys only.
    # のぼった is 登/昇 ambiguous in isolation but やま+のぼった is unambiguously 登
    content = content.replace("うみにいった", "海に行った")
    content = content.replace("うみいった", "海に行った")
    content = content.replace("やまにのぼった", "山を登った")
    content = content.replace("やまのぼった", "山を登った")
    content = content.replace("やまいった", "山に行った")
'''
marker = '    # #1732: bare positive たべ/のむ + movement negative'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1755 applied')
