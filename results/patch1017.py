from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''(?P<drop_marker>だけは|だけ|のみ|こそ|すら|さえ|は)?'''
new='''(?P<drop_marker>ばっかり|ばかり|ばっか|だけは|だけ|のみ|こそ|すら|さえ|は)?'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
'''
new='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:よね|よ|ね|の)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:の)?[?？]$"
'''
new='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:の)?[?？]$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:のは|のを|の)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
'''
new='''    + r"(?P<topic>[^をはがにへ？\\s、。]{1,15}?)(?P<drop_marker>ばっかり|ばかり|ばっか)?(?P<action>" + "|".join(sorted(EVENT_DROP_WO_FUTURE_ACTIONS, key=len, reverse=True)) + r")(?:のは|のを|の)(?:やめた|やめる|取りやめた|取りやめる|取り止めた|取り止める|中止した|中止する|キャンセルした|キャンセルする)(?:よね|よ|ね|の)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
