# HermesAgent統合手順

cpu-llmの`memory_server.py`はOpenAI互換`/v1/chat/completions`エンドポイントを持つ。HermesAgentはOpenAI互換APIを指定できるため、base URLを向けるだけで利用できる。

## 起動

```bash
python memory_server.py
# http://localhost:8000 で待受
```

必要なもの:
- `checkpoints/japanese_greedy256_mem64_varietylong_seed1337.pt`(リポジトリに同梱)
- Python 3 + PyTorch(CPUで動く、GPU不要)

## HermesAgent側の設定

- base URL: `http://localhost:8000/v1`
- API key: 任意(サーバーは検証しない)
- model: 任意文字列

## 動作の特徴

- ユーザーが `好きなXはYです` と発言すると、サーバーがcanonical QA形式に正規化してepisodic memoryへ書き込む。以後の会話で `好きなXは？` や `Xは何が好きですか？` と聞くとmemoryから想起する
- memoryは`hermes_fast_memory.pt`へ永続化され、プロセス再起動後も残る
- 発言のたびにmemoryが更新される「経験学習」はデフォルトで有効

## 既知の制限

- 応答は短文かつ訓練分布内の日本語のみ。汎用assistant応答はまだ研究段階
- memoryが混雑している状態でfactを陳述すると、`はい`ではなく記憶済みfactを返してしまうことがある(ack混線、調整中)
- 長文の生成速度はCPU依存で数ms/charオーダー
