# Databricks notebook source
# MAGIC %md
# MAGIC # レベル2: Genie Code と一緒に分析する
# MAGIC
# MAGIC このノートブックのゴールは、コードを全部自分で書かずに、Genie Code に頼みながら分析を進める体験です。
# MAGIC
# MAGIC Genie Code は、以前は Databricksアシスタントと呼ばれていた機能です。コードの提案に加えて、コードの実行やエラーの修正まで進めます。
# MAGIC
# MAGIC 使うデータは `samples.nyctaxi.trips` (ニューヨークのタクシーの乗車データ) です。乗車時刻、距離、料金が入っています。
# MAGIC
# MAGIC 進め方:
# MAGIC
# MAGIC 1. 右上のコンピュートで「Serverless」を選ぶ
# MAGIC 2. 上から順に進める
# MAGIC 3. 終わったら、同じフォルダーの `genie_agents.md` に進む

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ1: データを見る

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM samples.nyctaxi.trips LIMIT 100

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ2: セルの中で Genie Code にコードを書いてもらう
# MAGIC
# MAGIC 次の空のセルにカーソルを置き、`Cmd + I` (Mac) または `Ctrl + I` (Windows) を押すと、セルの中に Genie Code の入力欄が出ます。
# MAGIC
# MAGIC 日本語で次のように入力してみてください。
# MAGIC
# MAGIC ```
# MAGIC samples.nyctaxi.trips を使って、乗車距離 (trip_distance) の帯ごとに平均料金 (fare_amount) を計算して
# MAGIC ```
# MAGIC
# MAGIC 生成されたコードを読み、問題なければ採用して実行します。意図と違う場合は、追加の指示を出して直してもらいます。

# COMMAND ----------

# ここで Genie Code を呼び出して、コードを生成してみてください (Cmd+I / Ctrl+I)


# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ3: 同じ集計を SQL と PySpark で書く
# MAGIC
# MAGIC 曜日ごとの乗車件数と平均料金を、まず SQL で出します。

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT
# MAGIC   date_format(tpep_pickup_datetime, "E") AS day_of_week,
# MAGIC   count(*) AS trips,
# MAGIC   round(avg(fare_amount), 2) AS avg_fare
# MAGIC FROM samples.nyctaxi.trips
# MAGIC GROUP BY day_of_week
# MAGIC ORDER BY trips DESC

# COMMAND ----------

# MAGIC %md
# MAGIC 同じ処理を PySpark で書くと次のようになります。pandas を使ったことがある方は、書き方が近いことが分かると思います。
# MAGIC
# MAGIC 結果の「テーブル」タブの右の「+」→「可視化」で、曜日ごとの件数を棒グラフにしてみてください。

# COMMAND ----------

from pyspark.sql import functions as F

trips = spark.table("samples.nyctaxi.trips")
result = (
    trips.withColumn("day_of_week", F.date_format("tpep_pickup_datetime", "E"))
    .groupBy("day_of_week")
    .agg(
        F.count("*").alias("trips"),
        F.round(F.avg("fare_amount"), 2).alias("avg_fare"),
    )
    .orderBy(F.desc("trips"))
)

display(result)

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ4: 複数の手順をまとめて Genie Code に頼む
# MAGIC
# MAGIC 画面右上の Genie Code のアイコンをクリックして、右側にペインを開きます。入力欄に、次のような複数の手順を含む依頼を入れてみてください。
# MAGIC
# MAGIC ```
# MAGIC samples.nyctaxi.trips を使って、乗車距離が長いほど料金が高くなるかを調べてください。
# MAGIC - 相関係数を計算する
# MAGIC - 散布図で可視化する
# MAGIC - 結果から言えることを3行でまとめる
# MAGIC ```
# MAGIC
# MAGIC Genie Code は、データの確認、コードの作成、実行、結果のまとめまでを順に進めます。途中で変更の承認を求められたら、内容を読んでから承認してください。
# MAGIC
# MAGIC **見ておきたいところ**
# MAGIC
# MAGIC - Genie Code がどんな順番で作業を進めたか
# MAGIC - 作られたコードは、ステップ3で読んだ PySpark とどこが違うか
# MAGIC - まとめの文章は、グラフから読み取れる内容と合っているか

# COMMAND ----------

# MAGIC %md
# MAGIC ## まとめと次のステップ
# MAGIC
# MAGIC - セルの中で Genie Code を呼び出して、日本語からコードを生成できた
# MAGIC - SQL と PySpark で同じ集計を書き、可視化できた
# MAGIC - 複数の手順をまとめて Genie Code に頼めた
# MAGIC
# MAGIC 次は `genie_agents.md` で、SQL を書かずに日本語の質問だけでデータを調べます。
