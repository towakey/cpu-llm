src = open('memory_server.py').read()
anchor = '    content = content.replace("かいものいく", "買い物に行く")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1697: flu-season health residuals — はなみず keyed + はきけ junk topic きけ closure
    # (leading-は strip instance, phrase-keyed preempt)
    content = content.replace("はなみずでた", "鼻水が出た")
    content = content.replace("はなみずがでた", "鼻水が出た")
    content = content.replace("はきけした", "吐き気がした")
    content = content.replace("はきけがした", "吐き気がした")
    content = content.replace("たいおんはかった", "体温を測った")
    content = content.replace("たいおんをはかった", "体温を測った")
    content = content.replace("ねつさがった", "熱が下がった")
    content = content.replace("ねつがさがった", "熱が下がった")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1697 applied')
