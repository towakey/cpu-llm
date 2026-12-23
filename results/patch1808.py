src = open('memory_server.py').read()
wave = '''
    content = content.replace("でぃずにーぷらすをみた", "ディズニープラスを見た")
    content = content.replace("でぃずにーぷらすをみて", "ディズニープラスを見て")
    content = content.replace("りついーとした", "リツイートした")
    content = content.replace("りついーとして", "リツイートして")
    content = content.replace("じゃがいもをたべた", "ジャガイモを食べた")
    content = content.replace("じゃがいもをたべて", "ジャガイモを食べて")
    content = content.replace("さつまいもをたべた", "サツマイモを食べた")
    content = content.replace("さつまいもをたべて", "サツマイモを食べて")
    content = content.replace("やきいもをたべた", "焼き芋を食べた")
    content = content.replace("やきいもをたべて", "焼き芋を食べて")
'''
anchor = '    content = content.replace("かぷちーのをのんで", "カプチーノを飲んで")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1808 applied')
