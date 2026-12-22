# apply AFTER battery423 completes — two-part fix for そうだんした junk-topic corruption
src = open('memory_server.py').read()

# part 1: conversion — そうだん→相談, single dominant reading, substring-safe
anchor = 'content = content.replace("ばすけ", "バスケ")'
addition = anchor + '''
        # #1669: 相談 is high-frequency family/work vocabulary; hh input backtracks into
        # a junk ん-topic (write-ack lying). single dominant reading, no compound collision
        content = content.replace("そうだん", "相談")'''
assert src.count(anchor) == 1
src = src.replace(anchor, addition, 1)

# part 2: general guard at central validation — ん is never a noun topic; latent for
# other unconverted hh inputs that hit the same backtracking machinery
old_check = '''    if not topic or invalid_ni_initial_topic(topic):
        return None'''
new_check = '''    if not topic or topic == "ん" or invalid_ni_initial_topic(topic):
        return None'''
assert src.count(old_check) == 1
src = src.replace(old_check, new_check, 1)
open('memory_server.py','w').write(src)
print('patch1669 applied')
