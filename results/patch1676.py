# apply AFTER battery426 completes — online ordering fix
src = open('memory_server.py').read()
anchor = '    content = content.replace("はなししました", "話しました")'
addition = anchor + '''
    # #1676: おんらいん must convert BEFORE the らいん→LINE loop runs — otherwise the
    # communication conversion fires inside おんらいん and produces the mixed-script
    # nonsense topic おんLINEかいぎ (write-ack lying, scan-confirmed). longer-first
    # ordering principle
    content = content.replace("おんらいん", "オンライン")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1676 applied')
