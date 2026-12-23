src = open('memory_server.py').read()
wave = '''
    content = content.replace("あみものをした", "編み物をした")
    content = content.replace("あみものをして", "編み物をして")
    content = content.replace("ぬいものをした", "裁縫をした")
    content = content.replace("ぬいものをして", "裁縫をして")
    content = content.replace("もけいをつくった", "模型を作った")
    content = content.replace("もけいをつくって", "模型を作って")
    content = content.replace("きってをあつめた", "切手を集めた")
    content = content.replace("きってをあつめて", "切手を集めて")
    content = content.replace("でんわでしゃべった", "電話で話した")
    content = content.replace("でんわでしゃべって", "電話で話して")
    content = content.replace("でんしゃにのらなかった", "電車に乗らなかった")
    content = content.replace("をかかなかった", "を書かなかった")
    content = content.replace("をかわなかった", "を買わなかった")
'''
anchor = '    content = content.replace("がすだいを払って", "ガス代を払って")'
idx = src.index(anchor) + len(anchor) + 1
src = src[:idx] + '\n' + wave + '\n' + src[idx:]
open('memory_server.py','w').write(src)
print('patch1805 applied')
