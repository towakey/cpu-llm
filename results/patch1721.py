src = open('memory_server.py').read()
anchor = '''    # #1720: New Year activity vocabulary — unambiguous keyed forms, season-relevant'''
assert src.count(anchor) == 1
wave = '''    # #1721: movement plan hh — Xいくよてい keyed on destinations. negative いかない
    # does not contain the いくよてい substring. mirrors the #1685-#1688 いった wave destinations
    for dest_hh, dest_kanji in (
        ("しんねんかい", "新年会"), ("ぼうねんかい", "忘年会"), ("はつもうで", "初詣"),
        ("かいしゃ", "会社"), ("がっこう", "学校"), ("びょういん", "病院"),
        ("じっか", "実家"), ("おんせん", "温泉"), ("しぶや", "渋谷"),
        ("かいもの", "買い物"), ("すーぱー", "スーパー"), ("こんびに", "コンビニ"),
        ("くうこう", "空港"), ("えき", "駅"), ("ぎんこう", "銀行"),
    ):
        content = content.replace(dest_hh + "にいくよてい", dest_kanji + "に行く予定")
        content = content.replace(dest_hh + "いくよてい", dest_kanji + "に行く予定")
        content = content.replace(dest_hh + "にいく予定", dest_kanji + "に行く予定")
        content = content.replace(dest_hh + "いく予定", dest_kanji + "に行く予定")
        # post-conversion keying (upstream-conversion ordering lesson, 4th instance):
        # destinations whose nouns convert upstream (初詣 etc) need kanji-form keys —
        # by the time this loop runs the hh destination may already be kanji
        content = content.replace(dest_kanji + "にいくよてい", dest_kanji + "に行く予定")
        content = content.replace(dest_kanji + "いくよてい", dest_kanji + "に行く予定")
'''
src = src.replace(anchor, wave + anchor, 1)
open('memory_server.py','w').write(src)
print('patch1721 applied')
