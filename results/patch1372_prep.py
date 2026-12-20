# prepared for post-battery140 application — bulk reverse-extraction entries for
# everyday object/personal verbs missing from EVENT_INTRANSITIVE_ACTION_TOPICS.
# precedent: 買った/閉めた already present (object verbs). stems follow masu-form.
VERBS = [
    ("作った", "作り"), ("聞いた", "聞き"), ("借りた", "借り"), ("出した", "出し"),
    ("履いた", "履き"), ("着た", "着"), ("片付けた", "片付け"), ("釣った", "釣り"),
    ("投げた", "投げ"), ("閉じた", "閉じ"), ("運んだ", "運び"), ("割った", "割り"),
    ("折った", "折り"), ("引いた", "引き"), ("結んだ", "結び"), ("磨いた", "磨き"),
    ("焼いた", "焼き"), ("煮た", "煮"), ("蒸した", "蒸し"), ("炒めた", "炒め"),
    ("拭いた", "拭き"), ("干した", "干し"), ("畳んだ", "畳み"), ("縫った", "縫い"),
    ("切った", "切り"), ("貼った", "貼り"), ("塗った", "塗り"), ("巻いた", "巻き"),
    ("包んだ", "包み"), ("詰めた", "詰め"), ("並べた", "並べ"), ("積んだ", "積み"),
    ("選んだ", "選び"), ("比べた", "比べ"), ("調べた", "調べ"), ("確かめた", "確かめ"),
    ("試した", "試し"), ("練習した", "練習"), ("予習した", "予習"), ("復習した", "復習"),
]
MASU_IRREGULAR = {}
def polite(stem, past):
    return past[:-1] + "ました"
print("entries prepared:", len(VERBS))
