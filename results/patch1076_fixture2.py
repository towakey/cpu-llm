from pathlib import Path
p=Path('test_server_event_memory.py')
s=p.read_text()
# chain_place pin: pre-#1076 locations were never compound-indexed, so the pin captured the
# old empty behavior. `家で本を読んだ` asserts the reading happened at home — 家 is a truthful
# retrieval key (#1043/#1070 precedent の意図的flip)
old='    and srv.event_compound_topics(chain_place_parse[1]) == []'
new='    and srv.event_compound_topics(chain_place_parse[1]) == ["家", "本"]  # #1076でloc compound-index開通: 意図的flip'
assert s.count(old)==1
s=s.replace(old,new,1)
# polarity pins: game912 の `昨日公民館で2時間待った` が #1076 で正しく公民館 key に乗るようになり
# 102日前 fixture と同居する。recall/index はexact equality から membership+polarity検証へ。
# positive retract(行った不在)とnegative echo(行かなかった存在)の意味検証は維持
old2='    "polarity_movement_exact": polarity_movement_query == "102日前公民館に行かなかった。",'
new2='    "polarity_movement_exact": "102日前公民館に行かなかった" in polarity_movement_query and "102日前公民館に行った。" not in polarity_movement_query.replace("行かなかった", ""),'
assert s.count(old2)==1
s=s.replace(old2,new2,1)
old3='    "polarity_movement_index": srv.experience_index.get("公民館") == ["102日前公民館に行かなかった"],'
new3='    "polarity_movement_index": "102日前公民館に行かなかった" in srv.experience_index.get("公民館", []) and "102日前公民館に行った" not in srv.experience_index.get("公民館", []),'
assert s.count(old3)==1
s=s.replace(old3,new3,1)
p.write_text(s)
print('fixture1076-2 updated')
