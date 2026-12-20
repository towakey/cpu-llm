from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
# drop-wo positive potential actions after transport block
old='''    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
    "持ちました", "持った", "持って行きました", "持って行った", "持ってきました", "持ってきた",
    "持って行ってきました", "持って行ってきた",
'''
new='''    "連れました", "連れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた",
    "連れて行ってきました", "連れて行ってきた",
    "持ちました", "持った", "持って行きました", "持って行った", "持ってきました", "持ってきた",
    "持って行ってきました", "持って行ってきた",
    # short potential positives (`チケットではなく映画見れた` class): ら抜き/godan-e forms are
    # unambiguously potential, unlike full られる forms which also encode passive. 取れた/入れた
    # stay excluded: they collide with spontaneous/intransitive and plain transitive readings
    "見れました", "見れた", "買えました", "買えた", "食べれました", "食べれた", "飲めました", "飲めた",
    "読めました", "読めた", "書けました", "書けた", "作れました", "作れた",
    "聞けました", "聞けた", "聴けました", "聴けた", "送れました", "送れた",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# intransitive positive potential actions near base activity entries
old='''    "泳いだ": "泳ぎ", "泳ぎました": "泳ぎ",
    "遊んだ": "遊び", "遊びました": "遊び",
'''
new='''    "泳いだ": "泳ぎ", "泳ぎました": "泳ぎ",
    # short potential positives are episodic achievement readings (`昨日泳げた` = managed to
    # swim), matching #533's existing potential-query normalization. full られる forms stay
    # out here because they are passive-ambiguous
    "見れた": "見", "見れました": "見", "買えた": "買い", "買えました": "買い",
    "食べれた": "食べ", "食べれました": "食べ", "飲めた": "飲み", "飲めました": "飲み",
    "読めた": "読み", "読めました": "読み", "書けた": "書き", "書けました": "書き",
    "作れた": "作り", "作れました": "作り", "聞けた": "聞き", "聞けました": "聞き", "聴けた": "聞き", "聴けました": "聞き",
    "送れた": "送り", "送れました": "送り", "寝れた": "寝", "寝れました": "寝",
    "泳げた": "泳ぎ", "泳げました": "泳ぎ",
    "遊んだ": "遊び", "遊びました": "遊び",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    "走った": "走り", "走りました": "走り",
'''
new='''    "走った": "走り", "走りました": "走り",
    "走れた": "走り", "走れました": "走り",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    "遊んだ": "遊び", "遊びました": "遊び",
    "泣いた": "泣き", "泣きました": "泣き",
'''
# note after prior insertion the first line occurs in augmented block; replace second occurrence context now
new='''    "遊んだ": "遊び", "遊びました": "遊び",
    "遊べた": "遊び", "遊べました": "遊び",
    "泣いた": "泣き", "泣きました": "泣き",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
old='''    "話した": "話", "話しました": "話",
'''
new='''    "話した": "話", "話しました": "話",
    "話せた": "話", "話せました": "話",
'''
assert s.count(old)==1
s=s.replace(old,new,1)
# positive-potential forms do not auto-open negative potential scope through the surrogate deriver
old='''        positive_casual = candidates[0]
        if stem.endswith("てき") and positive_casual == direct:
'''
new='''        positive_casual = candidates[0]
        # positive short-potential coverage does not settle negative-potential scope: without
        # this gate the polite entries would silently derive `見れなかった` write support as a
        # side effect of the positive lexicon. negative potential has separate polarity semantics
        if positive_casual in POTENTIAL_TO_PLAIN_PAST:
            continue
        if stem.endswith("てき") and positive_casual == direct:
'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patched')
