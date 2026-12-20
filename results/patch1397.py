from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# 1. EVENT_TIME_PATTERN: approximate ago-forms (`2週間くらい前`/`3日ほど前`) — high-frequency
# casual speech, same inversion family (`くらい前を2週間泳いだ` nonsense). echo stays verbatim
# so the approximation is truthful; resolution uses the numeric part (documented approximation
# like 最近)
old_pat = r"|[0-9]+週間前|[一二三四五六七八九十]週間前|[0-9]+ヶ月前|[一二三四五六七八九十]ヶ月前|[0-9]+年前|[一二三四五六七八九十]年前|半年前|[0-9]+時間前|[一二三四五六七八九十]時間前|[0-9]+分前|[一二三四五六七八九十]分前|"
new_pat = r"|[0-9]+週間前|[一二三四五六七八九十]週間前|[0-9]+ヶ月前|[一二三四五六七八九十]ヶ月前|[0-9]+年前|[一二三四五六七八九十]年前|半年前|[0-9]+時間前|[一二三四五六七八九十]時間前|[0-9]+分前|[一二三四五六七八九十]分前|[0-9]+(?:日|週間|ヶ月|年|時間|分)(?:くらい|ぐらい|ほど)前|[一二三四五六七八九十]+(?:日|週間|ヶ月|年|時間|分)(?:くらい|ぐらい|ほど)前|"
assert old_pat in src, 'pattern anchor missing'
src = src.replace(old_pat, new_pat, 1)

# 2. resolution: normalize the approx infix away BEFORE the exact-ago regexes — the verbatim
# surface is untouched (canonical_surface keeps user words); only resolution approximates.
# canonicalize kanji numerals same as exact forms: strip the approx marker first so the
# exact-ago canonicalizers apply
old_canon = '''    ago_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間前", time_word)'''
new_canon = '''    approx_ago = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])(?P<unit>日|週間|ヶ月|年|時間|分)(?:くらい|ぐらい|ほど)前", time_word)
    if approx_ago:
        return str(parse_count_text(approx_ago.group("count"))) + approx_ago.group("unit") + "前"
    ago_week = re.fullmatch(r"(?P<count>[0-9]+|[一二三四五六七八九十])週間前", time_word)'''
assert old_canon in src, 'canon anchor missing'
src = src.replace(old_canon, new_canon, 1)

p.write_text(src)
print('#1397 step1 patched')
compile(src, 'memory_server.py', 'exec')
print('compiles')
