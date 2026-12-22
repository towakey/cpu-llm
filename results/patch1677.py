# apply AFTER battery427 completes — health phrase-keyed conversions
src = open('memory_server.py').read()
anchor = '    content = content.replace("おんらいん", "オンライン")'
addition = anchor + '''
    # #1677: health tracking phrases — せき/ねつ/びょういんいった are daily-health-log
    # staples. all phrase-keyed: せき is 関/席-homophonic bare, but せきでた/せきがでた
    # only reads 咳; びょういんいった — 言った-to-hospital is not a construction;
    # わくちんうった/おなかこわした likewise keyed by the object noun
    content = content.replace("せきがでた", "咳が出た")
    content = content.replace("せきでた", "咳が出た")
    content = content.replace("ねつがでた", "熱が出た")
    content = content.replace("ねつでた", "熱が出た")
    content = content.replace("くしゃみでた", "くしゃみが出た")
    content = content.replace("びょういんいった", "病院に行った")
    content = content.replace("びょういんにいった", "病院に行った")
    content = content.replace("わくちんうった", "ワクチンを打った")
    content = content.replace("おなかこわした", "お腹を壊した")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1677 applied')
