src = open('memory_server.py').read()
anchor = '    content = content.replace("ばいとをやすんだ", "バイトを休んだ")'
assert src.count(anchor) == 1
addition = anchor + '''
    # #1706: karaoke destination + はしをわたった leading-は junk instance
    content = content.replace("からおけいった", "カラオケに行った")
    content = content.replace("からおけにいった", "カラオケに行った")
    content = content.replace("カラオケいった", "カラオケに行った")
    content = content.replace("カラオケにいった", "カラオケに行った")
    content = content.replace("はしをわたった", "橋を渡った")
    content = content.replace("はしわたった", "橋を渡った")'''
src = src.replace(anchor, addition, 1)
open('memory_server.py','w').write(src)
print('patch1706 applied')
