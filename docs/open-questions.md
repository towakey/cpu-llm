# 意見募集中の未解決課題

この研究で今詰まっている問題を整理しています。アーキテクチャ、学習方法、評価方法、実験設計など、断片的な意見でも歓迎です。

## 意見の出し方

1. GitHub Issuesで新しいIssueを作る
2. `Research question / architecture feedback` テンプレートを選ぶ
3. 対象の課題ID（例: `Q1`）を書く
4. 思いつきレベルでもよいので意見を書く

小さな指摘、関連研究、直感、反証になりそうな実験案も歓迎です。

## Q1: 記憶保持と書き換えのトレードオフ

### 現象

forgetting係数を大きくすると新しい経験へ書き換えやすいが、無関係なnoiseで古いmemoryがすぐ消える。小さくするとmemoryは残るが、書き換えに複数回の経験が必要になる。

### 現在の証拠

- `alpha_scale=0.1`: noise 1episodeでほぼ忘却
- `alpha_scale=0.001`: noise 16episode後も約85.8%保持
- `theta_scale=0.2`: `Qz`後に`Qa`を12回入れると`a`がtop-1
- `theta_scale=0.4`: 学習後はrewriteが悪化

### 聞きたいこと

- surpriseに応じてalpha/thetaを変えるなら、何を入力にするのがよいか
- prediction error、keyの類似度、memory内の既存responseのどれを使うべきか
- 人間の記憶のように「重要なものだけ残す」仕組みを小さく実装できるか

## Q2: one-shot memoryが弱い

### 現象

`Qz Rx Sc`を1回だけ見せた場合、平均確率は30-37%程度で3つ中1つしかtop-1にならない。2回見せると90%前後まで上がる。一方、日本語の制約付きfactではmeta-training後にone-shot persistent recallが成立した。ただしランダムnovel valueは14/20で、2-3文字valueの連鎖copyが残課題。

### 聞きたいこと

- これはmemory容量不足か、key/queryの一致不足か、outer modelの学習不足か
- one-shotで覚えるにはmemory_dimを上げるべきか、key設計を変えるべきか
- fast-weight memoryとは別にepisodic memoryを持たせるべきか

## Q3: memory容量と干渉の測り方

### 現象

複数pairを入れると、先に入れたpairほど強く、後のpairほど弱い傾向がある。memory_dim=32でどこまで保持できるか不明。

### 聞きたいこと

- capacity curveは何pairで測るのがよいか
- keyをランダム化・直交化する方法はあるか
- 低次元線形memoryの限界を超えるには nonlinear memoryが必要か

## Q4: 通常LM性能との両立

### 現象

fast memory単独学習ではShakespeare val loss 1.706だったが、associative recallと半々でmultitask学習すると1.946まで悪化した。baselineのconv×3+Lite GQAは1.687。

### 聞きたいこと

- memory taskとLM taskを交互に学習する方法は適切か
- associative taskの比率を下げるべきか、カリキュラムにすべきか
- memoryを使わない通常文ではmemory出力を抑える仕組みが必要か

## Q5: CPU速度と実装方法

### 現象

推論forwardはmemory読み取り専用で約2.05ms、更新ありで約4.76ms。一方、学習iterationは約38msかかる。Pythonループの逐語更新がボトルネック。

### 聞きたいこと

- アーキテクチャを保ったままchunkwiseに近似する方法はあるか
- 更新を毎tokenではなく数tokenごとにしても能力は残るか
- 研究段階でPyTorchのまま最適化すべきか、C++/Rust拡張を検討すべきか

## Q6: HermesAgentで実用化するための学習データ

### 現象

文字レベルの小規模日本語instructionで定型5プローブはexactになったが、一般化はほぼ未確認。OpenAI互換APIは動くが、HermesAgentの実用回答には程遠い。

### 聞きたいこと

- 小規模instruction tuningに使う現実的なデータ量はどれくらいか
- 英語/日本語のどちらを先に対象にすべきか
- 文字レベルのまま限界を見るべきか、早期にBPE/sentencepieceへ移るべきか

## Q7: 評価方法

### 現象

通常のLM loss、copy、associative recallは測っているが、実際のエージェント利用で必要な能力とずれている可能性がある。

### 聞きたいこと

- エージェント memoryに必要な最小能力は何か
- 「ユーザーの好みを覚える」「前回の決定を覚える」「修正指示を反映する」ような実用benchmarkを小さく作れるか
- memoryが役に立つ場面と害になる場面をどう分けて評価すべきか

## Q8: series-local memoryとpersistent memoryの分離

### 現象

生成中にmemory更新を止めるとresponse-only instruction学習と分布がずれ、日本語応答精度が落ちた。一方、promptを先に永続memoryへ書き込んでから生成すると、promptを反復しやすくなった。現在は生成中はseries-localな更新として使い、永続memoryへのcommitは応答完了後にしているが、同じ行列を2つの時間尺度で使い回している。

### 聞きたいこと

- series-local scratch memoryとpersistent memoryを別行列にすべきか
- token identityに強いkeyやn-gram memoryを追加すべきか
- persistent memoryへのcommitを応答全体・重要部分・エラー時だけに限定すべきか
- 生成中のmemory更新をchunk化・近似化しても能力が保てるか


## Q9: 無関係なmemoryを通常応答へ混ぜない方法

### 現象

3件のfactをpersistent memoryへ入れると、それらは正しくrecallできる一方、`こんにちは`への挨拶が`あおです。`になったり、fact確認へのackが別のfactになったりする。memory recall精度と通常会話の両立が実用上の最大課題になっている。negative memory trainingで20/20まで改善したが、さらにmemory量が増えた場合に保てるかは未検証。

### 聞きたいこと

- memory outputにrelevance gateを付けるべきか。その場合、何をrelevance信号にするか
- queryとmemory keyのcosine類似度、prediction error、attention entropyのどれが使えるか
- 通常会話はmemory readを弱め、fact質問だけ強める仕組みをouter trainingだけで学べるか

## Q10: semantic retrievalとexact copyを分離すべきか

### 現象

bigram-token keyを持つfast-weight memoryは、multi-fact 10/10、memoryあり通常応答20/20まで来た。一方、random 3文字valueを使う7カテゴリ容量評価では14/21で、3文字目のcopyや語尾が崩れる。memory_dimを128へ増やしても改善しなかった。

key-value episodic cacheも試したが、宣言文と質問文の表現差を越えられず、null slotや言語priorへ逃げてmemory recall 0になった。診断では`ユーザー`や`応答`など表層的なkeyへ一致していた。

### 聞きたいこと

- semantic retrieval用memoryとexact copy用memoryを分けるhybridは有効か
- copy用keyはunigram/bigram/hidden stateのどれがよいか
- cache retrievalで宣言文から質問文への表現差を埋めるには何が必要か
- memoryへ書く単位をtoken遷移ではなくfact単位にすべきか

## 参考リンク

- [研究方向](research-direction.md)
- [研究ログ](research-log.md)
- [実験結果JSON](../results/)


## Q11: sparse copy memoryを安定化できるか

one-hot sparse keyはdense key干渉を減らすはずだが、現状の分離channel実装ではscaling 24/49に失敗した。write時hidden valueとresponse時に必要な表現のずれ、最初数tokenのcontext不一致、dense/sparse channel間のerror共有が候補。context-independentなtoken valueとchannel別output projectionを持つcopy memoryを設計できるか。

## Q12: copy cacheをCPU実用速度にできるか

### 現象

semantic fast memory + confidence-gated sparse copy cacheで、合成capacity 21/21、scaling 49/49に到達した。一方、生成速度はfast-weight copy版の約1.67ms/charから約2.67ms/charへ悪化した。cacheはtokenごとのattention参照に加え、現状の推論が全prefixを逐token再計算している。

### 聞きたいこと

- cache retrievalをkeyの量化・hash・top-k近似で削れるか
- max entriesやturn単位pruningを自然文でどう設計すべきか
- copy cacheとfast-weight copyを用途に応じて切り替えるべきか
- 生成時のKV/cacheを明示的に保持して全prefix再計算を消せるか

## Q13: symbolic copy cacheとweight圧縮memoryの境界

### 現象

exact copyはsparse key cacheが強く、semantic retrievalはfast-weight memoryが使えている。しかしHermesAgentで必要な経験には、厳密copyだけでなく要約・手続き・失敗反省も含まれる。それらをcacheへそのまま入れると容量と検索が問題になる。

### 聞きたいこと

- どの経験をcacheへ残し、どの経験をfast weightへ圧縮すべきか
- cache entryをfact/turn単位にまとめる方法はあるか
- copy cacheのentryを後からfast weightへ蒸留するsleep/consolidationは有効か
