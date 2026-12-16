# レベル3b: Lakebase Search でベクトル検索とキーワード検索を試す

Lakebase は、Databricks の中で使える PostgreSQL のデータベースです。分析用のレイクハウスとは別に、アプリや AI エージェントが読み書きするデータを置く場所として使います。使っていない間は計算資源が止まるので、待機中の費用がかかりません。

Lakebase Search (ベータ版) は、この Lakebase に検索の機能を足す新しい機能です。意味の近さで探すベクトル検索と、単語の一致で探すキーワード検索を、PostgreSQL の SQL から使えます。

ここでは、次の順に進めます。

1. Lakebase のプロジェクトを開き、SQL を実行する (準備)
2. Lakebase Search を有効にして、ベクトル検索とキーワード検索を試す
3. 2つの検索を組み合わせるハイブリッド検索を試す

参考記事: [Lakebase Search (ベータ) を試してみた: Databricks AI Searchとどう使い分けるのか](https://qiita.com/taka_yayoi/items/95a510bfda30d24a7d43)

## 始める前に

- Free Edition で作れる Lakebase のプロジェクトは1つです。すでにプロジェクトがある方は、それを使ってください
- Lakebase Search は、一度有効にすると無効に戻せません。有効にするときに、プロジェクトの計算資源が再起動し、つながっている接続が切れます。動かしているアプリがあるプロジェクトでは、タイミングに気をつけてください
- Lakebase の画面は、英語の表示が多く残っています。この手順書では、画面に出ている英語の名前をそのまま書いています

## 1. プロジェクトを開く

1. 画面右上の「アプリを切り替え」(9つの点のアイコン) をクリックする
2. 「Lakebase Postgres」を選ぶ
3. プロジェクトがない場合は、右上の「New project」をクリックして、名前を付けて作成する
4. 一覧からプロジェクトの名前をクリックする

プロジェクトを作ると、`production` というブランチと、`databricks_postgres` というデータベースが用意されます。Lakebase は「プロジェクト → ブランチ → データベース」という構成です。

## 2. SQL Editor で PostgreSQL を使う

左のメニューの「SQL Editor」を開きます。エディターに次の SQL を貼り付けて、「Run」を押します。

```sql
CREATE TABLE IF NOT EXISTS memo (
  id serial PRIMARY KEY,
  name text,
  created_at timestamptz DEFAULT now()
);
INSERT INTO memo (name) VALUES ('JEDAI'), ('Databricks'), ('Lakebase');
SELECT * FROM memo;
```

複数の SQL をまとめて実行すると、結果は SQL ごとのタブ (`1: CREATE`、`2: INSERT 3`、`3: SELECT 3`) に分かれて表示されます。最後のタブを開くと、`SELECT` の結果が見られます。

ここで動いているのは Spark SQL ではなく PostgreSQL です。`serial` や `timestamptz` は PostgreSQL の型です。

しばらく使っていないプロジェクトでは、最初の1回だけ実行に数秒かかります。止まっていた計算資源が起動するためです。

## 3. Lakebase Search を有効にする

1. 左のメニューの「Settings」を開く
2. 一番下の「Lakebase Search」まで進む
3. 「Enable Lakebase Search」をクリックする
4. 確認の画面で注意書きを読み、「Enable」をクリックする

「Lakebase Search is enabled for this project.」と表示されれば完了です。

## 4. 拡張機能を入れる

「SQL Editor」に戻り、次の SQL を実行します。

```sql
CREATE EXTENSION IF NOT EXISTS lakebase_vector CASCADE;
CREATE EXTENSION IF NOT EXISTS lakebase_text;

SELECT extname, extversion FROM pg_extension
WHERE extname IN ('lakebase_vector', 'lakebase_text', 'vector');
```

最後の `SELECT` のタブに3行が返れば、拡張機能が入っています。

| 拡張機能 | 役割 |
| --- | --- |
| `vector` (pgvector) | ベクトルを保存する型と、距離を計算する演算子 |
| `lakebase_vector` | ベクトル検索を速くするインデックス (`lakebase_ann`) |
| `lakebase_text` | キーワード検索のインデックス (`lakebase_bm25`) |

## 5. ベクトル検索とキーワード検索を試す

検索用のテーブルを作ります。ベクトルは本来、文章をエンベディングのモデルに通して作ります。ここでは仕組みを見るために、3つの数字を手で入れています。

```sql
CREATE TABLE documents (
  id        SERIAL PRIMARY KEY,
  title     TEXT NOT NULL,
  body      TEXT NOT NULL,
  embedding VECTOR(3),
  body_tsv  TSVECTOR
);

CREATE INDEX ON documents USING lakebase_ann (embedding vector_cosine_ops);

INSERT INTO documents (title, body, embedding, body_tsv) VALUES
  ('Postgres overview', 'Postgres is an open-source relational database.', '[0.1, 0.2, 0.3]', to_tsvector('english', 'Postgres is an open-source relational database.')),
  ('Vector search guide', 'Vector search finds semantically similar results.', '[0.4, 0.5, 0.6]', to_tsvector('english', 'Vector search finds semantically similar results.')),
  ('Full-text search', 'BM25 ranking improves keyword search relevance.', '[0.7, 0.8, 0.9]', to_tsvector('english', 'BM25 ranking improves keyword search relevance.'));

CREATE INDEX documents_body_bm25 ON documents USING lakebase_bm25 (body_tsv);
```

キーワード検索のインデックスは、データを入れた後に作ります。インデックスを作るときに、テーブル全体での単語の出やすさを計算するためです。

ベクトル検索を実行します。`<=>` は2つのベクトルの距離を計算する演算子で、値が小さいほど似ています。

```sql
SELECT id, title, embedding <=> '[0.1, 0.2, 0.3]' AS dist
FROM documents
ORDER BY dist
LIMIT 5;
```

キーワード検索を実行します。

```sql
SELECT id, title,
  body_tsv <@> to_bm25query(to_tsvector('english', 'database'), 'documents_body_bm25') AS score
FROM documents
ORDER BY score
LIMIT 5;
```

**見ておきたいところ**

- ベクトル検索では、`[0.1, 0.2, 0.3]` と同じベクトルを持つ `id = 1` の距離が 0 になり、一番上に来る
- キーワード検索のスコアはマイナスの値で返る。値が小さいほど、質問との関係が強い
- 「database」を含む `id = 1` だけがマイナスのスコア (-0.98 前後) になり、含まない行のスコアは `-0` になる

## 6. ハイブリッド検索を試す

ベクトル検索とキーワード検索の結果を、1つの順位にまとめます。距離とスコアは単位が違うので、そのまま足せません。そこで、それぞれの検索での順位を使います。順位が上のものほど大きな点を付け、2つの検索の点を足します。この方法を RRF (Reciprocal Rank Fusion) と呼びます。

```sql
WITH vector_ranked AS (
  SELECT id, RANK() OVER (ORDER BY dist) AS rank
  FROM (
    SELECT id, embedding <=> '[0.1, 0.2, 0.3]' AS dist
    FROM documents
    ORDER BY dist
    LIMIT 40
  ) v
),
keyword_ranked AS (
  SELECT id, RANK() OVER (ORDER BY score) AS rank
  FROM (
    SELECT id, body_tsv <@> to_bm25query(to_tsvector('english', 'database'), 'documents_body_bm25') AS score
    FROM documents
    ORDER BY score
    LIMIT 40
  ) k
)
SELECT d.id, d.title,
  COALESCE(1.0 / (60 + v.rank), 0) + COALESCE(1.0 / (60 + k.rank), 0) AS rrf_score
FROM documents d
LEFT JOIN vector_ranked v ON d.id = v.id
LEFT JOIN keyword_ranked k ON d.id = k.id
WHERE v.id IS NOT NULL OR k.id IS NOT NULL
ORDER BY rrf_score DESC, d.id
LIMIT 10;
```

両方の検索で1位だった `id = 1` の点が一番大きくなり、一番上に来ます。

## 7. 日本語の文章で気をつけること

日本語の文章は単語の間に空白がないので、そのままではキーワード検索が効きません。次の SQL で、文章がどう分けられるかを確かめられます。

```sql
SELECT to_tsvector('english', 'LakebaseはDatabricksが提供するマネージドPostgresです。');
```

文全体が1つの単語として扱われます。日本語でキーワード検索を使うには、インデックスを作る前に、文章を単語に分ける処理が必要です。詳しくは参考記事を見てください。

## うまくいかないとき

長い間使っていなかったプロジェクトでは、SQL Editor の上部のコンピュートが「No computes」のままで、「primary」を選べないことがあります。ブランチが自動でアーカイブされたときに、コンピュートが無効になっているためです。

この場合は、ワークスペースのノートブックで次のコードを実行すると、コンピュートを有効に戻せます。`my-project` の部分は、Settings の「Resource name」に出ている自分のプロジェクトの名前に置き換えてください。

```python
from databricks.sdk import WorkspaceClient
from databricks.sdk.service import postgres as pg

w = WorkspaceClient()
name = "projects/my-project/branches/production/endpoints/primary"

# 無効になっているかを確かめます。disabled=True なら無効です
print(w.postgres.get_endpoint(name=name).status.disabled)

# 有効に戻します
w.postgres.update_endpoint(
    name=name,
    endpoint=pg.Endpoint(
        name=name,
        spec=pg.EndpointSpec(
            endpoint_type=pg.EndpointType.ENDPOINT_TYPE_READ_WRITE,
            disabled=False,
        ),
    ),
    update_mask=pg.FieldMask(field_mask=["spec.disabled"]),
).wait()
```

実行したあとで SQL Editor を開き直すと、「primary」が選ばれた状態になります。

## Databricks AI Search との使い分け

Databricks には、検索のための機能として Databricks AI Search もあります。

| | Databricks AI Search | Lakebase Search |
| --- | --- | --- |
| 検索する場所 | 検索専用のエンドポイント (API) | アプリが使う PostgreSQL (SQL) |
| 主な使い手 | RAG、エージェント | PostgreSQL を使うアプリ |
| 業務データとの結合 | 検索結果を受け取ってからアプリで結合する | 1つの SQL で JOIN できる |

エージェントが資料を検索する用途なら Databricks AI Search、アプリの中の検索機能なら Lakebase Search、という使い分けになります。

## 後片付け

試したテーブルが要らなくなったら、次の SQL で消せます。

```sql
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS memo;
```

## 参考

- [Lakebase Postgres (日本語ドキュメント)](https://docs.databricks.com/aws/ja/oltp/projects)
- [Lakebase Search (日本語ドキュメント)](https://docs.databricks.com/aws/ja/oltp/projects/lakebase-search)
- [Databricks Free EditionでLakebaseをバックエンドにしたDatabricks Appsを動かしてみる](https://qiita.com/taka_yayoi/items/bd9802bce072940fd59d)
- [Databricks Free Edition + Lakebase で「記憶を持つ」LangGraphエージェントを動かす](https://qiita.com/taka_yayoi/items/2ab8f7fc484e834e216b)
