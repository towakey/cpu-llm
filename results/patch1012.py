from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''    + r"(?P<topic>[^をは？\\s、。]{1,15})を(?:(?P<action>[^。？]{1,30}?)(?:のは|のを))?(?:やめた|やめる|取りやめた|取りやめる|中止した|中止する|中止になった|キャンセルした|キャンセルする|キャンセルになった)(?:よね|よ|ね|の)?。?$"
'''
new='''    + r"(?P<topic>[^をは？\\s、。]{1,15})を(?:(?P<action>[^。？]{1,30}?)(?:のは|のを|の))?(?:やめた|やめる|取りやめた|取りやめる|中止した|中止する|中止になった|キャンセルした|キャンセルする|キャンセルになった)(?:よね|よ|ね|の)?。?$"
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    # nominalized cessation/cancellation (`行くのをやめた`) is not an occurrence of topic `の`;
    # status semantics are still unsupported, so reject rather than indexing the inverse as an event
    if re.search(r"(?:のを|ことを)(?:やめ|取りやめ|取り止め|中止|キャンセル)", normalized):
        return None
'''
new='''    # nominalized cessation/cancellation (`行くのをやめた`/`行くのやめた`) is not an occurrence
    # of topic `の`; status semantics are still unsupported, so reject rather than indexing the inverse as an event
    if re.search(r"(?:のを|の|ことを)(?:やめ|取りやめ|取り止め|中止|キャンセル)", normalized):
        return None
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
