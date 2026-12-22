src = open('memory_server.py').read()
wave = '''    # #1783: medical noun conversions — unambiguous readings
    content = content.replace("ちゅうしゃ", "注射")
    content = content.replace("けんこうしんだん", "健康診断")
    content = content.replace("にんしんした", "妊娠した")
    content = content.replace("にんしんを", "妊娠を")
    content = content.replace("けがを", "怪我を")
    content = content.replace("けがにん", "怪我人")
    content = content.replace("ほねをおった", "骨を折った")
    content = content.replace("ほねを", "骨を")
    content = content.replace("ちゅうしゃをうった", "注射を打った")
    content = content.replace("注射をうった", "注射を打った")
    content = content.replace("わくちんをうった", "ワクチンを打った")
'''
marker = '    # #1782: ceremony/social event conversions'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1783 applied')
