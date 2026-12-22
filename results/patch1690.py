src = open('memory_server.py').read()
anchor = '    content = content.replace("にほんにいきたい", "日本に行きたい")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1690: あたたかかった contains the substring かかった (took-time verb) — the frame
    # junk-parses topic あたた+verb かかった (write-ack lying). keyed conversion preempts;
    # the string is unique to the warm-adjective inflection, zero collision
    content = content.replace("あたたかかった", "暖かかった")
    content = content.replace("あたたかい", "暖かい")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1690 applied')
