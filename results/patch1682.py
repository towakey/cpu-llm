# apply AFTER battery429 completes (chain after 1681) — communication 送った keyed wave
src = open('memory_server.py').read()
anchor = '    content = content.replace("じっかかえった", "実家に帰った")'
addition = anchor + '''
    # #1682: communication 送った keyed — 見送った-class compounds are みおくった-shaped
    # and never contain the noun-keyed strings. daily communication-log staples
    content = content.replace("めーるをおくった", "メールを送った")
    content = content.replace("めーるおくった", "メールを送った")
    content = content.replace("てがみをおくった", "手紙を送った")
    content = content.replace("てがみおくった", "手紙を送った")
    content = content.replace("にもつをおくった", "荷物を送った")
    content = content.replace("にもつおくった", "荷物を送った")
    content = content.replace("らいんをおくった", "LINEを送った")
    content = content.replace("らいんおくった", "LINEを送った")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1682 applied')
