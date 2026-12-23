src = open('memory_server.py').read()
wave = '''
    content = content.replace("しけんにうかなかった", "試験に受からなかった")
    content = content.replace("からあげをたべなかった", "唐揚げを食べなかった")
    content = content.replace("しっとしなかった", "嫉妬しなかった")
    content = content.replace("かーてんをあけなかった", "カーテンを開けなかった")
    content = content.replace("かみをとかした", "髪をとかした")
    content = content.replace("かみをとかして", "髪をとかして")
    content = content.replace("かみをかわかした", "髪を乾かした")
    content = content.replace("かみをかわかして", "髪を乾かして")
    content = content.replace("がすだいをはらった", "ガス代を払った")
    content = content.replace("がすだいをはらって", "ガス代を払って")
    content = content.replace("がすだいを払った", "ガス代を払った")
    content = content.replace("がすだいを払って", "ガス代を払って")
'''
anchor = '    content = content.replace("はなにみずをあげて", "花に水をあげて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1804 applied')
