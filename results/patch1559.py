src = open('memory_server.py').read()
# intransitive nominal cancel: add のは variant (drop-wo frame already has it)
old1 = '''    + r"(?P<action>" + "|".join(sorted((action for action in EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS if not action.endswith("ます")), key=len, reverse=True)) + r")(?:のを|の|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"'''
assert src.count(old1) == 1
new1 = '''    + r"(?P<action>" + "|".join(sorted((action for action in EVENT_INTRANSITIVE_FUTURE_ACTION_TOPICS if not action.endswith("ます")), key=len, reverse=True)) + r")(?:のは|のを|の|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"'''
src = src.replace(old1, new1)
# suru nominal cancel: same variant coverage
old2 = '''    + r"(?P<topic>[^をはがにへ？\\s、。]{2,15}?)(?P<action>する)(?:のを|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"'''
assert src.count(old2) == 1
new2 = '''    + r"(?P<topic>[^をはがにへ？\\s、。]{2,15}?)(?P<action>する)(?:のは|のを|の|ことを)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
print('applied1559')
