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

`Qz Rx Sc`を1回だけ見せた場合、平均確率は30-37%程度で3つ中1つしかtop-1にならない。2回見せると90%前後まで上がる。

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

現在のモデルは文字レベルShakespeareで学習している。OpenAI互換APIは動くが、HermesAgentの実用回答はできない。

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

## 参考リンク

- [研究方向](research-direction.md)
- [研究ログ](research-log.md)
- [実験結果JSON](../results/)
