src = open('memory_server.py').read()
wave = '''
    content = content.replace("かいものをしてかえった", "買い物をして帰った")
    content = content.replace("かいものをしてかえって", "買い物をして帰って")
    content = content.replace("おんがくをきいた", "音楽を聴いた")
    content = content.replace("おんがくをきいて", "音楽を聴いて")
    content = content.replace("おんがくをききながら", "音楽を聴きながら")
    content = content.replace("あるきながら", "歩きながら")
    content = content.replace("はたらきながら", "働きながら")
    content = content.replace("がうちにきた", "が家に来た")
    content = content.replace("がうちにきて", "が家に来て")
    content = content.replace("かふぇらてをのんだ", "カフェラテを飲んだ")
    content = content.replace("かふぇらてをのんで", "カフェラテを飲んで")
    content = content.replace("かぷちーのをのんだ", "カプチーノを飲んだ")
    content = content.replace("かぷちーのをのんで", "カプチーノを飲んで")
'''
anchor = '    content = content.replace("たのまれて", "頼まれて")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1807 applied')
