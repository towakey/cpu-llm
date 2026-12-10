# HermesAgent統合手順

cpu-llmの`memory_server.py`はOpenAI互換`/v1/chat/completions`エンドポイントを持つ。HermesAgentはOpenAI互換APIを指定できるため、base URLを向けるだけで利用できる。

## 起動

```bash
python memory_server.py
# http://localhost:8000 で待受
```

必要なもの:
- `checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`(リポジトリに同梱、約2.4MB)
- Python 3 + PyTorch(CPUで動く、GPU不要)

## HermesAgent側の設定

- base URL: `http://localhost:8000/v1`
- API key: 任意(サーバーは検証しない)
- model: 任意文字列

## 動作の特徴

- ユーザーが `好きなXはYです` と発言すると、サーバーがcanonical QA形式に正規化してepisodic memoryへ書き込む。以後の会話で `好きなXは？` や `Xは何が好きですか？` と聞くとmemoryから想起する
- memoryは`hermes_fast_memory.pt`、fact索引は`hermes_knowledge.json`、event索引は`hermes_experience_index.json`へ永続化され、プロセス再起動後も残る
- 発言のたびにmemoryが更新される「経験学習」はデフォルトで有効

## 動作上の注意

- 会話履歴は全てプロンプトに使われる(conversational prefix学習済みのprefix5以降)。連続性はmemoryが担い、履歴は補助。句点なしのfact発言はサーバー側でcanonical形式に正規化される
- `temperature`は0(greedy)を推奨。copy retrievalはsamplingに弱い
- full-history client前提。直前のevent writeや1件回答を履歴から復元し、`いや、3回だけ`のようなbare correctionの誤参照を防ぐ。履歴を送らないclientでは従来のsingle-dialogue stateへfallbackする

## 現在pilotで使える範囲

- `好きなXはYです`、一般的な`XはYです`factの記憶・recall・訂正
- `昨日映画を見た`、`明日歯医者に行く`、`疲れた`系のevent記憶、time/query、回数・時間量、negative、cancel、correction
- wiki/pokemonなど事前ingestしたfactの短文回答

## 既知の制限

- 応答は短文かつ訓練分布内の日本語のみ。汎用assistant応答はまだ研究段階
- 迷う入力は知ったかぶりせずunknown fallbackになることがある。これは仕様寄りだが、対話としては素っ気ない
- 複数client/並行requestの厳密なconversation-state分離は未実装。個人pilotなら実害は小さいが、複数人共有は非推奨
- 長文生成や自由な雑談は弱い。現状はmemory/groundingの検証用モデル
