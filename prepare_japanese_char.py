import pickle
import random
from pathlib import Path
import numpy as np

root = Path(__file__).parent / 'data' / 'japanese_char'
root.mkdir(parents=True, exist_ok=True)
random.seed(1337)
people = ['私','僕','彼','彼女','ユーザー']
foods = ['寿司','ラーメン','カレー','りんご','味噌汁']
colors = ['青','赤','白','黒','緑']
places = ['東京','大阪','京都','北海道','沖縄']
animals = ['猫','犬','鳥','魚','兎']
texts = []
for p in people:
  for f in foods:
    texts += [f'{p}は{f}が好きです。', f'ユーザー: 何が好きですか\n応答: {p}は{f}が好きです。']
  for c in colors:
    texts += [f'{p}は{c}い空を見ました。', f'ユーザー: 何色が好きですか\n応答: {c}が好きです。']
  for pl in places:
    texts += [f'{p}は{pl}へ行きました。', f'ユーザー: どこへ行きましたか\n応答: {pl}へ行きました。']
  for a in animals:
    texts += [f'{p}は{a}を飼っています。', f'ユーザー: 何を飼っていますか\n応答: {a}を飼っています。']
texts += [
'ユーザー: こんにちは\n応答: こんにちは。何を手伝いますか。',
'ユーザー: おはよう\n応答: おはようございます。',
'ユーザー: ありがとう\n応答: どういたしまして。',
'ユーザー: 名前は\n応答: 私は小さな日本語モデルです。',
'ユーザー: 好きな食べ物は\n応答: 寿司が好きです。',
'ユーザー: 今日の天気は\n応答: 天気の情報はまだ持っていません。',
'ユーザー: 日本語で答えて\n応答: はい。日本語で答えます。',
'ユーザー: 覚えてください。好きな色は青です\n応答: 好きな色は青ですね。覚えました。',
]
random.shuffle(texts)
text='\n'.join(texts*8)+'\n'
chars=sorted(set(text))
stoi={c:i for i,c in enumerate(chars)}; itos={i:c for c,i in stoi.items()}
ids=np.array([stoi[c] for c in text],dtype=np.uint16)
n=int(len(ids)*0.9)
(root/'train.bin').write_bytes(ids[:n].tobytes()); (root/'val.bin').write_bytes(ids[n:].tobytes())
(root/'input.txt').write_text(text,encoding='utf-8')
with open(root/'meta.pkl','wb') as f: pickle.dump({'vocab_size':len(chars),'itos':itos,'stoi':stoi},f)
print('chars',len(text),'vocab',len(chars),'train',n,'val',len(ids)-n)
