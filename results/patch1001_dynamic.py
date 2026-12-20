from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''DROP_WO_SURU_STYLE_STEMS = {"確認し", "予約し"}
SURU_FUTURE_NOUNS = frozenset(SURU_CHAIN_NOUNS) | frozenset((
    "確認", "予約", "注文", "投稿", "比較", "交換", "利用", "更新", "練習", "現像",
    "完成", "運転", "キャンセル", "変更", "提出", "準備", "連絡", "返事", "電話", "作成",
    "編集", "印刷", "整理", "検討", "説明", "報告", "翻訳", "発注", "納品", "梱包",
    "計量", "補強", "製本", "装丁", "校閲", "コピー",
))
_DROP_WO_NEGATIVE_TO_POSITIVE = None
'''
new = '''DROP_WO_SURU_STYLE_STEMS = {"確認し", "予約し"}
_DROP_WO_NEGATIVE_TO_POSITIVE = None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''def polite_future_casual_form(action):
    casual = polite_future_to_casual().get(action)
    if casual:
        return casual
    if action.endswith("します"):
        noun = action[:-len("します")]
        if noun in SURU_FUTURE_NOUNS:
            return noun + "する"
    return None


def casual_suru_future_polite_form(action):
    if action.endswith("する") and action[:-len("する")] in SURU_FUTURE_NOUNS:
        return action[:-len("する")] + "します"
    return None
'''
new = '''def polite_future_casual_forms(action):
    forms = []
    mapped = polite_future_to_casual().get(action)
    if mapped:
        forms.append(mapped)
    if action.endswith("します"):
        stem = action[:-len("ます")]
        noun = action[:-len("します")]
        if len(noun) >= 2:
            forms.append(noun + "する")
        if len(stem) >= 2:
            forms.append(stem[:-1] + "す")
    return tuple(dict.fromkeys(forms))


def casual_suru_future_polite_form(action):
    if action.endswith("する") and len(action) > 2:
        return action[:-len("する")] + "します"
    return None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    if polite_terminal and polite_future_casual_form(match.group("verb")) is None:
        return None
'''
new = '''    if polite_terminal and not polite_future_casual_forms(match.group("verb")):
        return None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                            future_casual = polite_future_casual_form(yn_verb)
                            suru_polite = casual_suru_future_polite_form(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif future_casual or suru_polite:
                                polite_surface = yn_verb if future_casual else suru_polite
                                casual_surface = future_casual or yn_verb
                                if yn_object:
                                    object_action = future_object_event_action(yn_object, event)
                                    if object_action not in (polite_surface, casual_surface + "予定"):
                                        continue
                                elif "を" in event:
                                    if not event.endswith((polite_surface, casual_surface + "予定")):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in (polite_surface, casual_surface + "予定"):
                                        continue
                                elif not event.endswith((polite_surface, casual_surface + "予定")):
                                    continue
'''
new = '''                            future_casuals = polite_future_casual_forms(yn_verb)
                            suru_polite = casual_suru_future_polite_form(yn_verb)
                            if polite_casual:
                                if not event.endswith((yn_verb, polite_casual + "予定")):
                                    continue
                            elif future_casuals or suru_polite:
                                if future_casuals:
                                    polite_surfaces = (yn_verb,)
                                    casual_forms = future_casuals
                                else:
                                    polite_surfaces = (suru_polite,)
                                    casual_forms = (yn_verb,)
                                accepted_surfaces = polite_surfaces + tuple(form + "予定" for form in casual_forms)
                                if yn_object:
                                    object_action = future_object_event_action(yn_object, event)
                                    if object_action not in accepted_surfaces:
                                        continue
                                elif "を" in event:
                                    if not event.endswith(accepted_surfaces):
                                        continue
                                    event_topic = topic_for_event(event)
                                    object_action = future_object_event_action(event_topic, event) if event_topic else None
                                    if object_action not in accepted_surfaces:
                                        continue
                                elif not event.endswith(accepted_surfaces):
                                    continue
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
