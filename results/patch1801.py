src = open('memory_server.py').read()
wave = '''
    # #1801: casual contraction + hunger conversions
    content = content.replace("おなかへった", "お腹が減った")
    content = content.replace("おなかがへった", "お腹が減った")
    content = content.replace("かっちゃった", "買った")
    content = content.replace("のんじゃった", "飲んだ")
    content = content.replace("いっちゃった", "行った")
    content = content.replace("ねちゃった", "寝た")
'''
anchor = '    content = content.replace("いぬの散歩に行って", "犬の散歩に行って")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave.strip('\n') + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1801 applied')
