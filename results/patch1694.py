src = open('memory_server.py').read()
anchor = '    content = content.replace("はなみにいった", "花見に行った")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1694: december-seasonal residuals — kotatsu junk topic closure + winter activities.
    # full-string keyed, no compound-verb/negative collisions (enumerated)
    content = content.replace("こたつだした", "こたつを出した")
    content = content.replace("こたつをだした", "こたつを出した")
    content = content.replace("すきーいった", "スキーに行った")
    content = content.replace("すきーにいった", "スキーに行った")
    content = content.replace("すけーといった", "スケートに行った")
    content = content.replace("すけーとにいった", "スケートに行った")
    content = content.replace("ねんがじょうとどいた", "年賀状が届いた")
    content = content.replace("ねんがじょうがとどいた", "年賀状が届いた")
    content = content.replace("としこしそばをたべた", "年越しそばを食べた")
    content = content.replace("としこしそばたべた", "年越しそばを食べた")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1694 applied')
