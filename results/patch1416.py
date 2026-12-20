# #1416: unregistered katakana/lap counters corrupt object frame (`2セット泳いだ` →
# `昨日2セットを泳いだ` nonsense + unreachable key). `2丁` proves the count-unit
# registration path composes truthfully — extend the master quantity core with the
# sports/activity units. 強 approximant joins the duration strip (same class as 弱:
# quantity-anchored so no kanji-word collision). 周 bare excluded: 週間 backtrack risk;
# ゲーム/レーン/ターン/ピース marginal-artificial — documented residual
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()

# master quantity core at 808: insert units after パック (katakana/multi-char first for safe alternation)
old_core = "リットル|パック|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
new_core = "リットル|パック|セット|ラウンド|周回|ゲーム|個|匹|本|冊|枚|丁|袋|曲|羽|頭|台|軒|隻|足|話|ページ|章|巻|行|つ|種類|キロ|センチ|km|cm|mm|kg|g|ml|cc|L|m)"
count = text.count(old_core)
assert count >= 1, f"core anchor missing ({count})"
text = text.replace(old_core, new_core)

# 強 approximant strip: 弱 exists in the alternation — add 強 right after it
old_approx = "以上|だけ|未満|程度|弱|近く|も|きっかり|余り|あまり|ぴったり)"
new_approx = "以上|だけ|未満|程度|弱|強|近く|も|きっかり|余り|あまり|ぴったり)"
assert old_approx in text and new_approx not in text
text = text.replace(old_approx, new_approx, 1)
p.write_text(text)
print("patch ok, core replacements:", count)
