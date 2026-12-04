import json
import pickle
import random
from pathlib import Path

import numpy as np

root = Path(__file__).parent / "data" / "japanese_char"
root.mkdir(parents=True, exist_ok=True)
random.seed(1337)
EOS = "◆"

people = ["私", "僕", "彼", "彼女", "ユーザー"]
foods = ["寿司", "ラーメン", "カレー", "りんご", "味噌汁", "うどん", "パン"]
colors = ["青", "赤", "白", "黒", "緑", "黄色"]
places = ["東京", "大阪", "京都", "北海道", "沖縄", "福岡"]
animals = ["猫", "犬", "鳥", "魚", "兎", "ハムスター"]
hobbies = ["読書", "散歩", "映画", "音楽", "料理", "ゲーム"]

texts = []
examples = []

def qa(question, answer):
    text = f"ユーザー: {question}\n応答: {answer}{EOS}"
    texts.append(text)
    examples.append(text)

for person in people:
    for food in foods:
        texts.append(f"{person}は{food}が好きです。")
        qa("何が好きですか", f"{person}は{food}が好きです。")
        qa("好きな食べ物は何ですか", f"{food}です。")
        qa(f"{person}は{food}が好きですか", f"はい。{food}が好きです。")
    for color in colors:
        texts.append(f"{person}は{color}い空を見ました。")
        qa("何色が好きですか", f"{color}が好きです。")
        qa("空の色は何色ですか", f"{color}い空です。")
    for place in places:
        texts.append(f"{person}は{place}へ行きました。")
        qa("どこへ行きましたか", f"{place}へ行きました。")
        qa(f"{person}はどこにいますか", f"{place}にいます。")
    for animal in animals:
        texts.append(f"{person}は{animal}を飼っています。")
        qa("何を飼っていますか", f"{animal}を飼っています。")
        qa("好きな動物は何ですか", f"{animal}です。")
    for hobby in hobbies:
        qa("趣味は何ですか", f"{hobby}です。")
        qa(f"{hobby}が好きですか", f"はい。{hobby}が好きです。")

def memory_episode(kind, value):
    text = f"ユーザー: 好きな{kind}は{value}です。\n応答: はい。{EOS}\nユーザー: 好きな{kind}は？\n応答: {value}です。{EOS}"
    texts.append(text)
    examples.append(text)

for _ in range(20):
    for color in colors:
        memory_episode("色", color)
    for food in foods:
        memory_episode("食べ物", food)

fixed = [
    ("こんにちは", "こんにちは。何を手伝いますか。"),
    ("おはよう", "おはようございます。"),
    ("こんばんは", "こんばんは。"),
    ("ありがとう", "どういたしまして。"),
    ("名前は", "私は小さな日本語モデルです。"),
    ("今日の天気は", "天気の情報はまだ持っていません。"),
    ("日本語で答えて", "はい。日本語で答えます。"),
    ("英語が話せますか", "少しだけ話せます。"),
    ("元気ですか", "元気です。あなたはどうですか。"),
    ("さようなら", "さようなら。また話しましょう。"),
]
for _ in range(15):
    for question, answer in fixed:
        qa(question, answer)

random.shuffle(texts)
text = "\n".join(texts * 4) + "\n"
chars = sorted(set(text))
stoi = {c: i for i, c in enumerate(chars)}
itos = {i: c for c, i in stoi.items()}
ids = np.array([stoi[c] for c in text], dtype=np.uint16)
n = int(len(ids) * 0.9)
(root / "train.bin").write_bytes(ids[:n].tobytes())
(root / "val.bin").write_bytes(ids[n:].tobytes())
(root / "input.txt").write_text(text, encoding="utf-8")
(root / "examples.json").write_text(json.dumps(examples, ensure_ascii=False, indent=2), encoding="utf-8")
with open(root / "meta.pkl", "wb") as f:
    pickle.dump({"vocab_size": len(chars), "itos": itos, "stoi": stoi, "eos": EOS}, f)
print("chars", len(text), "vocab", len(chars), "train", n, "val", len(ids) - n)
