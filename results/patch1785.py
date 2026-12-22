src = open('memory_server.py').read()
wave = '''    # #1785: school lifecycle conversions — しょうがっこう must convert before bare
    # がっこう fires inside it (しょう学校 semi-corruption — axis 1); event/dest+にいった
    # keyed per noun-keyed method
    content = content.replace("しょうがっこう", "小学校")
    content = content.replace("しょう学校", "小学校")  # axis-5 cover
    content = content.replace("ちゅうがっこう", "中学校")
    content = content.replace("ちゅう学校", "中学校")  # axis-5 cover
    content = content.replace("こうこう", "高校")
    content = content.replace("ほいくえん", "保育園")
    content = content.replace("ようちえん", "幼稚園")
    content = content.replace("だいがく", "大学")
    content = content.replace("そつぎょうした", "卒業した")
    content = content.replace("そつぎょうを", "卒業を")
    content = content.replace("にゅうがくした", "入学した")
    content = content.replace("にゅうがくを", "入学を")
    content = content.replace("てんこうした", "転校した")
    content = content.replace("そうとうした", "早退した")
    content = content.replace("しけんにうかった", "試験に受かった")
    content = content.replace("試験にうかった", "試験に受かった")
    for sch_hh, sch_kanji in (("ほいくえん", "保育園"), ("ようちえん", "幼稚園"), ("しょうがっこう", "小学校"), ("ちゅうがっこう", "中学校"), ("こうこう", "高校"), ("だいがく", "大学")):
        content = content.replace(sch_hh + "にいった", sch_kanji + "に行った")
        content = content.replace(sch_kanji + "にいった", sch_kanji + "に行った")
        content = content.replace(sch_hh.replace("がっこう", "学校") + "にいった", sch_kanji + "に行った")  # axis-5 cover
'''
marker = '    # #1784: leisure destination+にいった keyed'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1785 applied')
