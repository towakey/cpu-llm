from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''def shimau_base_action(action):
    for aux, ending in (("てしまった", "た"), ("でしまった", "だ"), ("てしまいました", "た"), ("でしまいました", "だ")):
        if action.endswith(aux):
            return action[:-len(aux)] + ending
    return action


def past_action_surface_match(action_a, action_b):
'''
new = '''def shimau_base_action(action):
    for aux, ending in (("てしまった", "た"), ("でしまった", "だ"), ("てしまいました", "た"), ("でしまいました", "だ")):
        if action.endswith(aux):
            return action[:-len(aux)] + ending
    return action


def excess_base_past_forms(action):
    stem = None
    for aux in ("すぎました", "過ぎました", "すぎた", "過ぎた"):
        if action.endswith(aux):
            stem = action[:-len(aux)]
            break
    if not stem:
        return ()
    forms = [stem + "た", stem + "ました"]
    forms.extend(polite_godan_past_forms(stem))
    if stem.endswith("り"):
        forms.append(stem[:-1] + "った")
    return tuple(dict.fromkeys(forms))


def past_action_surface_match(action_a, action_b):
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    if past_action_surface_match(query_bare, event_bare):
        return True
    chain_parts = chained_intransitive_action_parts(event_bare)
'''
new = '''    if past_action_surface_match(query_bare, event_bare):
        return True
    # excess memory entails the plain action (`飲みすぎた` -> `飲んだ`), but not vice versa:
    # only reduce the STORED action, never infer excess from a plain memory
    if query_bare in excess_base_past_forms(event_bare):
        return True
    chain_parts = chained_intransitive_action_parts(event_bare)
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
