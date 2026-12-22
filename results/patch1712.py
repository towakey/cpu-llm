src = open('memory_server.py').read()
anchor = '    content = content.replace("でんしゃのり遅れた", "電車に乗り遅れた")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1712: life-event residuals — same keyed pattern; all keys unique, no negative/compound
    # collisions (enumerated: しあいかった⊄しあいなかった, etc)
    content = content.replace("こいびとできた", "恋人ができた")
    content = content.replace("かのじょできた", "彼女ができた")
    content = content.replace("かれしできた", "彼氏ができた")
    content = content.replace("こくはくした", "告白した")
    content = content.replace("こくはくをした", "告白をした")
    content = content.replace("しあいがあった", "試合があった")
    content = content.replace("しあいあった", "試合があった")
    content = content.replace("たいかいでた", "大会に出た")
    content = content.replace("たいかいにでた", "大会に出た")
    content = content.replace("くじあたった", "くじが当たった")
    content = content.replace("くじがあたった", "くじが当たった")
    content = content.replace("みちまよった", "道に迷った")
    content = content.replace("みちにまよった", "道に迷った")
    content = content.replace("がちゃまわした", "ガチャを回した")
    content = content.replace("がちゃをまわした", "ガチャを回した")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1712 applied')
