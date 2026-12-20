# #1418: count-unit correction dead zone closure — #1416 registered セット/ラウンド/周回/
# ゲーム write-side only; corrections (`いや、3セット泳いだ`) then double-write-corrupt
# (original survives + dateless write). strict same-unit gates compose automatically once
# the regexes admit the units (suffix comparison after numeral strip)
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old1 = 'COUNT_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:ページ|'
new1 = 'COUNT_QUANTITY_FULL_RE = re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:セット|ラウンド|周回|ゲーム|ページ|'
assert old1 in text and new1 not in text
text = text.replace(old1, new1, 1)
old2 = '分|ページ|冊|個|本|枚|杯|匹|頭|羽|台|軒|隻|足|話|丁|袋|曲|つ|種類|パック))$")'
new2 = '分|セット|ラウンド|周回|ゲーム|ページ|冊|個|本|枚|杯|匹|頭|羽|台|軒|隻|足|話|丁|袋|曲|つ|種類|パック))$")'
assert old2 in text and new2 not in text
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch ok")
