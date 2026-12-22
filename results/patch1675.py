# apply AFTER battery426 completes — はなし junk-topic closure
src = open('memory_server.py').read()
anchor = '    content = content.replace("がっこうがおわった", "学校が終わった")'
addition = anchor + '''
    # #1675: `はなしした` — the leading-は strip eats the initial は and the write lands
    # as junk topic なし with nonsense surface 昨日なしした (write-ack lying, severe).
    # phrase-keyed conversion before the strip; bare はなし has 放し/離し homophones
    # so only the suru-phrase shapes are safe
    content = content.replace("はなしした", "話した")
    content = content.replace("はなしをした", "話をした")
    content = content.replace("はなしをしました", "話をしました")
    content = content.replace("はなししました", "話しました")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1675 applied')
