from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# 1. COUNT_QUANTITY_FULL_RE constant next to the other quantity regexes
old1 = '''TIME_DURATION_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分)")'''
assert src.count(old1) == 1
new1 = old1 + '''
# count-class quantities (`3ページ`/`2冊`/`5個`) — reading/object counter corrections are the
# same replacement semantics as duration/length but the gates below were duration/length-only
# (the comparator dispersion the manner/counter backlog documented). 回 is deliberately
# excluded — occurrence counts have their own correction machinery and pins
COUNT_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:ページ|冊|個|本|枚|杯|匹|頭|羽|台|軒|隻|足|話|丁|袋|曲|つ|種類|パック)$")'''
src = src.replace(old1, new1, 1)

# 2. same_quantity_unit_class count-class extension
old2 = '''def same_quantity_unit_class(left, right):
    return bool(
        (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(left) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(right))
        or (LENGTH_QUANTITY_FULL_RE.fullmatch(left) and LENGTH_QUANTITY_FULL_RE.fullmatch(right))
    )'''
assert src.count(old2) == 1
new2 = '''def same_quantity_unit_class(left, right):
    if (TIME_DURATION_QUANTITY_FULL_RE.fullmatch(left) and TIME_DURATION_QUANTITY_FULL_RE.fullmatch(right)) or (LENGTH_QUANTITY_FULL_RE.fullmatch(left) and LENGTH_QUANTITY_FULL_RE.fullmatch(right)):
        return True
    # count class is strict same-unit: `3ページ`→`10ページ` corrects, `3ページ`→`5冊` does not
    if COUNT_QUANTITY_FULL_RE.fullmatch(left or "") and COUNT_QUANTITY_FULL_RE.fullmatch(right or ""):
        left_unit = re.sub(r"^[0-9０-９一二三四五六七八九十百千万]+", "", left)
        right_unit = re.sub(r"^[0-9０-９一二三四五六七八九十百千万]+", "", right)
        return left_unit == right_unit
    return False'''
src = src.replace(old2, new2, 1)

# 3. ACTION_QUANTITY_CORRECTION_FULL_RE count units
old3 = '''ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分))$")'''
assert src.count(old3) == 1
new3 = '''ACTION_QUANTITY_CORRECTION_FULL_RE = re.compile(r"(?:(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m|時間半|時間|分間|分半|分|ページ|冊|個|本|枚|杯|匹|頭|羽|台|軒|隻|足|話|丁|袋|曲|つ|種類|パック))$")'''
src = src.replace(old3, new3, 1)

# 4. duration_quantity_text count tolerance
old4 = '''def duration_quantity_text(quantity):
    return quantity if quantity and DURATION_QUANTITY_FULL_RE.fullmatch(quantity) else None'''
assert src.count(old4) == 1
new4 = '''def duration_quantity_text(quantity):
    if quantity and (DURATION_QUANTITY_FULL_RE.fullmatch(quantity) or COUNT_QUANTITY_FULL_RE.fullmatch(quantity)):
        return quantity
    return None'''
src = src.replace(old4, new4, 1)
compile(src, 'memory_server.py', 'exec')
p.write_text(src)
print('patch1411 applied')
