# 研究方向

## 目標

CPUでも実用的に動く小規模LLMアーキテクチャを作り、最終的にHermesAgentなどのエージェントのローカルモデルとして使えるようにする。

単なる小型LLMではなく、**動作するたびに経験をmemoryへ書き込み、後の推論で再利用する**ことを目指している。

## 現在の仮説

```text
短畳み込み = ローカルな文章構造を安く処理
小さいAttention = 厳密な長距離参照
fast-weight memory = 経験を重みへ圧縮して保持
copy cache = token列の厳密な写しを疎key付きで保持
```

この3つを分業させれば、全部を大きなTransformerで処理するよりCPU向きになるはず、という仮説で進めている。

現在のモデル:

```text
token embedding
→ gated short conv(k=4) + SwiGLU ×3
→ Lite GQA attention ×1
→ semantic fast memory + confidence-gated sparse copy cache(memory_dim=64)
→ output head
```

## 分かってきたこと

- conv-onlyは速いが、厳密なコピー参照がほぼできない
- 小さいAttentionを1層足すだけでコピー参照は解決する
- fast-weight memoryは正規化とzero-initを入れるとassociative recallが約90%になる
- memoryは独立したepisodeをまたいで保持できる
- 無関係な入力を何度も見ても、forgettingを小さくすればmemoryは残る
- 生成時はmemory更新ありでseries-localに使い、永続memoryへのcommitは応答後に分ける必要がある
- 小規模日本語response-only instructionでは定型5プローブがexactになった
- token identityをmemory key/queryへ混ぜると未学習valueのcopyが大きく改善した
- memoryをAttentionの後ろへ置くとmulti-fact retrievalが大きく改善した
- semantic retrievalとexact copyを分け、copyだけsparse key cacheへ寄せると7カテゴリcapacity 21/21まで改善した
- copy cacheのconfidenceが高い間だけsemantic memoryを抑えるgateが、copy中のsemantic干渉防止に有効だった

## まだ解けていないこと

- one-shotで確実に覚えられない
- 古い記憶の保持と新しい記憶への書き換えがトレードオフ
- associative semantic memoryの容量・長期干渉はまだ十分に測れていない
- Shakespeare multitaskでは通常LM精度が落ちる
- 日本語は定型応答レベルで、HermesAgentの実用回答はまだできない
- series-local memoryとpersistent memoryの分離設計が未解決
- persistent memoryが無関係な通常応答へ干渉する問題が残る

詳細と意見募集中の課題は [open-questions.md](open-questions.md) にまとめている。

## 非目標

- ChatGPT級の汎用モデルをすぐ作ること
- 大規模GPUクラスタ前提の学習
- 既存LLMをそのままラップするだけのエージェント

## 進め方

1. 小さい合成タスクで能力を分離して測る
2. 通常LM lossだけで判断しない
3. 速度・参数量・memory保持・書き換えをセットで見る
4. 失敗も含めて `docs/research-log.md` と `results/` に残す
5. 定期的にGitHubへcommit/pushする

## これからの主な方向

1. surprise依存のadaptive memory更新
2. memory容量と干渉の測定
3. memory更新のCPUコスト削減
4. BPE/sentencepieceへの移行
5. HermesAgent向けinstructionデータでの検証
