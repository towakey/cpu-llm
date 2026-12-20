from pathlib import Path
path = Path('test_server_event_memory.py')
text = path.read_text()
old = '''print("game1005_future_past_mismatch_guard_ok:", game1005_ok)

print("game761_ok:", game761_ok)
'''
new = '''print("game1005_future_past_mismatch_guard_ok:", game1005_ok)


# #1006: excess-form plain entailment — `飲みすぎた`/`焼きすぎた` did perform the plain
# action, so plain queries must reach the verbatim excess memory. the implication is
# directional: a plain memory never proves the excess query
fallback1006 = "すみません、それにはまだ上手く答えられません。Factを教えてもらえれば覚えます。"
post("昨日柚子茶を飲みすぎた")
game1006_plain_query = post("昨日柚子茶を飲んだ？")
game1006_polite_query = post("昨日柚子茶を飲みましたか？")
game1006_wodrop_query = post("柚子茶飲んだ？")
game1006_wrong_action = post("昨日柚子茶を食べた？")
post("昨日焼き芋を焼いた")
game1006_excess_query_plain_memory = post("昨日焼き芋を焼きすぎた？")
game1006_plain_memory_still_exact = post("昨日焼き芋を焼いた？")
game1006_objectless_query = post("昨日寝た？")
game1006_helper_ok = all((
    "飲んだ" in srv.excess_base_past_forms("飲みすぎた"),
    "飲みました" in srv.excess_base_past_forms("飲みすぎた"),
    "食べた" in srv.excess_base_past_forms("食べすぎた"),
    "寝た" in srv.excess_base_past_forms("寝すぎた"),
    "働いた" in srv.excess_base_past_forms("働きすぎた"),
    "走った" in srv.excess_base_past_forms("走りすぎた"),
    "やった" in srv.excess_base_past_forms("やりすぎた"),
    "話した" in srv.excess_base_past_forms("話しすぎた"),
    "残業した" in srv.excess_base_past_forms("残業しすぎた"),
    "使った" in srv.excess_base_past_forms("使い過ぎました"),
    "見た" in srv.excess_base_past_forms("見すぎた"),
    not srv.excess_base_past_forms("飲んだ"),
))
game1006_ok = (
    game1006_helper_ok
    and game1006_plain_query == "昨日柚子茶を飲みすぎた。"
    and game1006_polite_query == "昨日柚子茶を飲みすぎた。"
    and game1006_wodrop_query == "昨日柚子茶を飲みすぎた。"
    and game1006_wrong_action == fallback1006
    and game1006_excess_query_plain_memory == fallback1006
    and game1006_plain_memory_still_exact == "昨日焼き芋を焼いた。"
    and game1006_objectless_query == "昨日寝すぎた。"
)
print("game1006_excess_plain_entailment_ok:", game1006_ok)

print("game761_ok:", game761_ok)
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    "game1005_future_past_mismatch_guard_ok": game1005_ok,
'''
new = '''    "game1005_future_past_mismatch_guard_ok": game1005_ok,
    "game1006_excess_plain_entailment_ok": game1006_ok,
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
