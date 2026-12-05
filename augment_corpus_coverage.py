"""Append kana-coverage episodes to the japanese_char corpus so the tokenizer
covers all hiragana/katakana. Run before prepare_japanese_greedy_tokens.py.
Idempotent: skips if coverage already present."""
import random
from pathlib import Path

ROOT = Path(__file__).parent
SRC = ROOT / "data" / "japanese_char" / "input.txt"

HIRA = "あいうえおかがきぎくぐけげこごさざしじすずせぜそぞただちぢつづてでとどなにぬねのはばぱひびぴふぶぷへべぺほぼぽまみむめもやゆよらりるれろわをん"
KATA = "アイウエオカガキギクグケゲコゴサザシジスズセゼソゾタダチヂツヅテデトドナニヌネノハバパヒビピフブプヘベペホボポマミムメモヤユヨラリルレロワヲンー"


def main():
    text = SRC.read_text(encoding="utf-8")
    missing = [c for c in HIRA + KATA if c not in text]
    if not missing:
        print("coverage already complete")
        return
    random.seed(1)
    pool = missing[:]
    kinds = ["もの", "こと", "ところ", "なにか", "はなし", "ことば"]
    add = []
    for _rep in range(3):
        random.shuffle(pool)
        for i in range(0, len(pool), 3):
            word = "".join(pool[i:i + 3])
            if len(word) < 2:
                word = word * 2
            kind = random.choice(kinds)
            add.append(f"ユーザー: 好きな{kind}は{word}です。\n応答: はい。◆\nユーザー: 好きな{kind}は？\n応答: {word}です。◆")
    SRC.write_text(text + "\n".join(add) + "\n", encoding="utf-8")
    print(f"added {len(add)} coverage episodes for {len(missing)} missing chars")


if __name__ == "__main__":
    main()
