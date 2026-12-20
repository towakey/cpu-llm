from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
repls = [
    ('# #1001: polite suru-compound future — closed suru nouns (`装丁しますか`) map to\n# canonical `する予定` without treating godan `見直します` as `見直する`; casual\n# inverse queries also reach polite exact memories', '# #1001: polite suru-compound future — `装丁しますか` maps to canonical `する予定`\n# by exact candidate surfaces, while godan `見直します` reaches `見直す予定`; casual\n# inverse queries also reach polite exact memories'),
    ('    srv.parse_future_yesno_plan_query("9月15日型紙を見直しますか") is None,\n    srv.parse_future_yesno_plan_query("9月15日製図しますか") is None,', '    srv.parse_future_yesno_plan_query("9月15日型紙を見直しますか") == ("9月15日", "型紙", "見直します"),\n    srv.parse_future_yesno_plan_query("9月15日製図しますか") == ("9月15日", "", "製図します"),\n    srv.parse_future_yesno_plan_query("9月15日羊毛布を編みますか") is None,'),
    ('post("9月15日見積書を確認します")\ngame1001_exact_object = post("9月15日見積書を確認しますか")\ngame1001_inverse_object = post("9月15日見積書を確認する？")', 'post("9月15日見積書を確認します")\ngame1001_exact_object = post("9月15日見積書を確認しますか")\ngame1001_inverse_object = post("9月15日見積書を確認する？")\npost("9月15日型紙を見直す")\ngame1001_godan_shi = post("9月15日型紙を見直しますか")\npost("9月15日製図をする")\ngame1001_split_polite = post("9月15日製図しますか")\ngame1001_split_casual = post("9月15日製図する？")'),
    ('    and game1001_inverse_object == "はい。9月15日見積書を確認します。"\n)', '    and game1001_inverse_object == "はい。9月15日見積書を確認します。"\n    and game1001_godan_shi == "はい。9月15日型紙を見直す予定。"\n    and game1001_split_polite == "はい。9月15日製図をする予定。"\n    and game1001_split_casual == "はい。9月15日製図をする予定。"\n)'),
]
for old, new in repls:
    assert text.count(old) == 1, old
    text = text.replace(old, new)
path.write_text(text)
print('patched')
