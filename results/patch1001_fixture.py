from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1000_nonmovement_polite_future_ok:", game1000_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1000_nonmovement_polite_future_ok:", game1000_ok)


# #1001: polite suru-compound future — closed suru nouns (`装丁しますか`) map to
# canonical `する予定` without treating godan `見直します` as `見直する`; casual
# inverse queries also reach polite exact memories
suru_future_parse_ok = all((
    srv.parse_future_yesno_plan_query("9月15日装丁しますか") == ("9月15日", "", "装丁します"),
    srv.parse_future_yesno_plan_query("9月15日同人誌を印刷しますか") == ("9月15日", "同人誌", "印刷します"),
    srv.parse_future_yesno_plan_query("9月15日型紙を見直しますか") is None,
    srv.parse_future_yesno_plan_query("9月15日製図しますか") is None,
))
post("9月15日装丁する")
game1001_objectless_cross = post("9月15日装丁しますか")
game1001_objectless_wrong = post("9月15日発注しますか")
post("9月15日発注します")
game1001_exact_objectless = post("9月15日発注しますか")
game1001_inverse_objectless = post("9月15日発注する？")
post("9月15日同人誌を印刷する")
game1001_object_cross = post("9月15日同人誌を印刷しますか")
game1001_wrong_object_action = post("9月15日同人誌を発注しますか")
post("9月15日見積書を確認します")
game1001_exact_object = post("9月15日見積書を確認しますか")
game1001_inverse_object = post("9月15日見積書を確認する？")
game1001_ok = (
    suru_future_parse_ok
    and game1001_objectless_cross == "はい。9月15日装丁する予定。"
    and game1001_objectless_wrong == "その予定は覚えていません。"
    and game1001_exact_objectless == "はい。9月15日発注します。"
    and game1001_inverse_objectless == "はい。9月15日発注します。"
    and game1001_object_cross == "はい。9月15日同人誌を印刷する予定。"
    and game1001_wrong_object_action == "その予定は覚えていません。"
    and game1001_exact_object == "はい。9月15日見積書を確認します。"
    and game1001_inverse_object == "はい。9月15日見積書を確認します。"
)
print("game1001_suru_polite_future_ok:", game1001_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1000_nonmovement_polite_future_ok": game1000_ok,
'''
new = '''    "game1000_nonmovement_polite_future_ok": game1000_ok,
    "game1001_suru_polite_future_ok": game1001_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
