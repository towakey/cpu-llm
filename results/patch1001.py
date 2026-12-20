from pathlib import Path
path = Path('memory_server.py')
text = path.read_text()
old = '''DROP_WO_SURU_STYLE_STEMS = {"確認し", "予約し"}
_DROP_WO_NEGATIVE_TO_POSITIVE = None
'''
new = '''DROP_WO_SURU_STYLE_STEMS = {"確認し", "予約し"}
SURU_FUTURE_NOUNS = frozenset(SURU_CHAIN_NOUNS) | frozenset((
    "確認", "予約", "注文", "投稿", "比較", "交換", "利用", "更新", "練習", "現像",
    "完成", "運転", "キャンセル", "変更", "提出", "準備", "連絡", "返事", "電話", "作成",
    "編集", "印刷", "整理", "検討", "説明", "報告", "翻訳", "発注", "納品", "梱包",
    "計量", "補強", "製本", "装丁", "校閲", "コピー",
))
_DROP_WO_NEGATIVE_TO_POSITIVE = None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    _POLITE_FUTURE_TO_CASUAL = result
    return result


_POLITE_PAST_TO_CASUAL = None
'''
new = '''    _POLITE_FUTURE_TO_CASUAL = result
    return result


def polite_future_casual_form(action):
    casual = polite_future_to_casual().get(action)
    if casual:
        return casual
    if action.endswith("します"):
        noun = action[:-len("します")]
        if noun in SURU_FUTURE_NOUNS:
            return noun + "する"
    return None


_POLITE_PAST_TO_CASUAL = None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''    if polite_terminal and match.group("verb") not in polite_future_to_casual():
        return None
'''
new = '''    if polite_terminal and polite_future_casual_form(match.group("verb")) is None:
        return None
'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                            future_casual = polite_future_to_casual().get(yn_verb)
'''
new = '''                            future_casual = polite_future_casual_form(yn_verb)
'''
assert text.count(old) == 1
text = text.replace(old, new)
path.write_text(text)
print('patched')
