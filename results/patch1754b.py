src = open('memory_server.py').read()
# remove the misplaced insertion at bare ばいと
misplaced = '''    # #1754: あるばいと longer-first — bare ばいと conversion below would otherwise
    # fire inside あるばいと producing wrong segmentation `あるバイト` (axis 7 class)
    content = content.replace("あるばいと", "アルバイト")
    content = content.replace("ばいと", "バイト")'''
if misplaced in src:
    src = src.replace(misplaced, '    content = content.replace("ばいと", "バイト")')
# insert before the earliest ばいと-keyed conversion (ばいとおわった line)
anchor = '    content = content.replace("ばいとおわった", "バイトが終わった")'
assert anchor in src
fix = '''    # #1754: あるばいと must convert before ANY ばいと-substring conversion (the いった
    # keyed leisure loop fires on the ばいといった substring inside あるばいといった,
    # producing wrong segmentation `あるバイト` — axis 7 cross-loop ordering class)
    content = content.replace("あるばいと", "アルバイト")
'''
src = src.replace(anchor, fix + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1754b applied')
