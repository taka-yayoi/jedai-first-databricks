# はじめてのDatabricks もくもく会 教材 (2027 新春)

JEDAI (Japan Enduser Group | Databricks Innovation) のもくもく会「はじめてのDatabricks」で使う教材です。すべて Databricks Free Edition で進められます。

- イベントページ: [はじめてのDatabricksもくもく会 2027 新春](https://jedai.connpass.com/event/416462/)
- 前回 (2026 夏) の教材は、ブランチ [`2026-summer`](https://github.com/taka-yayoi/jedai-first-databricks/tree/2026-summer) に残しています

## 進め方

運営が冒頭に実演したあと、各自のペースで進めます。分からないところは、いつでもチャットで質問してください。

自分に合うレベルのフォルダーを開いてください。

| フォルダー | 対象 | 内容 |
| --- | --- | --- |
| `level1/` | Databricks を初めて触る方 | ノートブック、SQL、可視化、テーブルの保存、Genie Code にノートブックを作ってもらう |
| `level2/` | 少し触ったことがある方 | Genie Code と一緒に分析する、Genie エージェントと Genie One に日本語で質問する |
| `level3/` | 経験のある方 | 最近の新機能を試す (サブエージェント、Lakebase Search、MLflow) |
| `extra/` | 時間が余った方 | Lakeflow Designer、Genie Code にまとめて作業を頼む |

初めての方は、level1 を最後まで進められれば十分です。経験のある方は、level2 や level3 から興味のあるものを選んでください。

## 事前準備

1. [Databricks Free Edition](https://www.databricks.com/jp/learn/free-edition) にサインアップする ([手順の日本語ドキュメント](https://docs.databricks.com/aws/ja/getting-started/free-edition))
2. 画面が英語の場合は、日本語に切り替える
   1. 画面右上の丸いアイコンをクリックして、Settings を開く
   2. Preferences を開く
   3. Language で日本語を選ぶ

## 教材を取り込む

1. 左のサイドバーの「ワークスペース」を開く
2. 右上の「作成」をクリックし、「Gitフォルダ」を選ぶ
3. 「GitリポジトリのURL」に次の URL を貼り付ける

   ```
   https://github.com/taka-yayoi/jedai-first-databricks
   ```

4. 「Gitフォルダを作成」をクリックする

数十秒で、教材のフォルダーが自分のワークスペースにできます。ノートブックを開いたら、右上のコンピュートが「Serverless」になっていることを確かめてください。

## 使うデータ

Free Edition に最初から入っている `samples` カタログのデータを使います。データのアップロードは要りません。

| テーブル | 内容 | 使う場所 |
| --- | --- | --- |
| `samples.tpch.orders` | 受注データ | level1 |
| `samples.nyctaxi.trips` | ニューヨークのタクシーの乗車データ | level2、extra |
| `samples.bakehouse` | 架空のベーカリーチェーンのデータ | level3a |

## 各レベルの内容

### level1: はじめてのDatabricks

- `01_first_steps` ノートブックの実行、SQL、可視化、テーブルの保存。最後に、Genie Code にノートブックを1本作ってもらいます

### level2: 日本語で頼んで分析する

- `02_genie_code` Genie Code にコードを書いてもらう、複数の手順をまとめて頼む
- `genie_agents.md` Genie エージェントを作って日本語で質問する、Genie One で質問する

### level3: 新機能を試す

興味のあるものを1つ選んでください。3つは独立しています。

- `03a_genie_subagents.md` Genie エージェントにサブエージェントを紐づけて、領域をまたぐ質問に答えさせる (ベータ版)
- `03b_lakebase.md` Lakebase Search で、ベクトル検索、キーワード検索、ハイブリッド検索を試す (ベータ版)
- `03c_mlflow_trace_eval` MLflow のトレースと評価で、生成AIアプリの品質を確かめる

### extra: 発展

- `lakeflow_designer.md` Lakeflow Designer で、コードを書かずにパイプラインを作る
- `lakeflow_pipeline_code.py` 同じパイプラインを Lakeflow Spark宣言型パイプライン (SDP) のコードで書く
- `genie_code_agent` Genie Code に、分析、パイプライン、ダッシュボードの作成をまとめて頼む

## Free Edition で気をつけること

- 使える計算資源はサーバーレスだけで、使える量に上限があります。上限を超えると、その日の残りの時間は計算資源が使えなくなります。データと設定は消えません
- 使える言語は Python と SQL です
- Lakebase のプロジェクトは1つまでです
- Genie と LLM には、短い時間に呼び出せる回数の上限があります。続けて実行してエラーになったら、少し待ってからやり直してください
- 最新の制限は [制限事項のドキュメント](https://docs.databricks.com/aws/ja/getting-started/free-edition-limitations) で確かめてください

## 次の一歩

- [【2027年版】Databricks初心者のための学習ガイド](https://qiita.com/taka_yayoi/items/81b6578681e0e02c139a) もくもく会のあとに、何をどの順で学ぶかをまとめています
- [JEDAI 2027 新春 Meetup! 事例トーク & LT大会](https://jedai.connpass.com/event/416016/) 2月5日 (金) に東京オフィスとオンラインで開催します。LT の登壇者も募集しています
- [Databricks Japanユーザー会JEDAIもくもく会まとめページ](https://qiita.com/taka_yayoi/items/9fd0176dca136264a8b5) これまでのもくもく会の資料と録画をまとめています

## 参考記事

- [はじめてのDatabricks](https://qiita.com/taka_yayoi/items/8dc72d083edb879a5e5d)
- [Databricks無料版で始めるGenie入門](https://qiita.com/taka_yayoi/items/b5f0dbe7d720dba369ca)
- [Databricks の Genie エージェントにサブエージェントを紐づけて、領域をまたぐ質問に答えさせる](https://qiita.com/taka_yayoi/items/9ac370f9ba9dd03a41e3)
- [Lakebase Search (ベータ) を試してみた](https://qiita.com/taka_yayoi/items/95a510bfda30d24a7d43)
- [Databricks の MLflow は今何ができるのか](https://qiita.com/taka_yayoi/items/6e18c15ed27bdd038182)
