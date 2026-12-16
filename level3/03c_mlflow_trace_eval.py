# Databricks notebook source
# MAGIC %md
# MAGIC # レベル3c: MLflow のトレースと評価で、生成AIアプリの品質を確かめる
# MAGIC
# MAGIC このノートブックのゴールは、次の2つを自分の手で動かすことです。
# MAGIC
# MAGIC - **トレース**: LLM を使ったアプリが1回の質問をどう処理したかを、段階ごとに記録して画面で読む
# MAGIC - **評価**: 回答の良し悪しを、スコアラー (採点の部品) でまとめて判定する
# MAGIC
# MAGIC 題材は、返品と送料の質問に答える小さな Q&A アプリです。資料を検索して、その資料をもとに LLM が答えます。
# MAGIC
# MAGIC 進め方:
# MAGIC
# MAGIC 1. 右上のコンピュートで「Serverless」を選ぶ
# MAGIC 2. 上から順にセルを実行する
# MAGIC 3. 各ステップの「画面で確かめる」に書いた場所を開いて、記録された内容を読む
# MAGIC
# MAGIC 参考記事: [Databricks の MLflow は今何ができるのか](https://qiita.com/taka_yayoi/items/6e18c15ed27bdd038182)

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ0: MLflow 3 をインストールする
# MAGIC
# MAGIC 次のセルを実行すると Python が再起動します。再起動のあとは、このセルより上で定義した変数は消えます。このノートブックでは最初のセルなので、そのまま下に進んでください。

# COMMAND ----------

# MAGIC %pip install -q --upgrade "mlflow[databricks]>=3.1.0" openai
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ1: エクスペリメントとモデルを決める
# MAGIC
# MAGIC MLflow は、記録を「エクスペリメント」という入れ物にまとめます。ここでは自分のホームフォルダーに、このノートブック用のエクスペリメントを作ります。
# MAGIC
# MAGIC `MODEL` には、LLM のエンドポイント名を指定します。使えるモデルはワークスペースによって違います。次のセルでエラーになった場合は、左メニューの「サービング」に出ているエンドポイント名に書き換えてください。

# COMMAND ----------

import mlflow
from databricks.sdk import WorkspaceClient

user = spark.sql("SELECT current_user()").first()[0]
mlflow.set_experiment(f"/Users/{user}/jedai-first-databricks-mlflow")

# OpenAI のクライアントで行う LLM の呼び出しを、自動でトレースに記録します
mlflow.openai.autolog()

client = WorkspaceClient().serving_endpoints.get_open_ai_client()
MODEL = "databricks-meta-llama-3-3-70b-instruct"

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ2: 小さな Q&A アプリを作る
# MAGIC
# MAGIC アプリは2つの関数でできています。
# MAGIC
# MAGIC - `search_docs`: 質問に関係する資料を探す (検索)
# MAGIC - `answer`: 探した資料を LLM に渡して、回答を作る
# MAGIC
# MAGIC 関数に `@mlflow.trace` を付けると、その関数の入力、出力、かかった時間がトレースに記録されます。

# COMMAND ----------

DOCS = {
    "返品": "商品到着後14日以内であれば返品できます。",
    "送料": "5,000円以上の注文は送料無料です。",
}


# span_type を付けると、画面でこの段階が検索だと分かるように表示されます
@mlflow.trace(span_type="RETRIEVER")
def search_docs(question: str) -> list[str]:
    return [text for key, text in DOCS.items() if key in question]


@mlflow.trace
def answer(question: str) -> str:
    docs = search_docs(question)
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "次の資料だけを根拠に、日本語で簡潔に答えてください。\n" + "\n".join(docs),
            },
            {"role": "user", "content": question},
        ],
    )
    content = response.choices[0].message.content
    # モデルによっては、本文が文字列ではなくブロックの配列で返ります
    if isinstance(content, list):
        content = "".join(b.get("text", "") for b in content if b.get("type") == "text")
    return content

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ3: 質問して、トレースを読む
# MAGIC
# MAGIC 次のセルを実行すると、回答の下にトレースが表示されます。
# MAGIC
# MAGIC **画面で確かめる**
# MAGIC
# MAGIC - `answer` の下に、`search_docs` と LLM の呼び出し (Completions) が並んでいる
# MAGIC - `search_docs` をクリックすると、検索で取れた資料が出力に入っている
# MAGIC - LLM の呼び出しをクリックすると、LLM に渡したメッセージと、返ってきた回答が読める

# COMMAND ----------

answer("返品はいつまでできますか?")

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ4: うまく答えられない質問を試す
# MAGIC
# MAGIC 資料にない内容を質問します。回答がおかしいときに、どの段階に原因があるのかをトレースで確かめます。
# MAGIC
# MAGIC 実行する前に、`search_docs` の出力がどうなるかを予想してみてください。
# MAGIC
# MAGIC **画面で確かめる**
# MAGIC
# MAGIC - `search_docs` の出力に資料は入っているか
# MAGIC - LLM に渡したメッセージに、根拠になる資料は入っているか
# MAGIC
# MAGIC 検索で資料が取れていなかったのか、資料はあったのに LLM が読み違えたのかを切り分けられるのが、トレースを取る理由です。

# COMMAND ----------

answer("支払い方法には何がありますか?")

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ5: 評価データとスコアラーを用意して、まとめて判定する
# MAGIC
# MAGIC 1件ずつ目で読む方法は、件数が増えると続きません。そこで、質問と「回答に含まれているべき事実」の組を評価データとして用意し、スコアラーに判定させます。
# MAGIC
# MAGIC ここで使うスコアラーは3つです。
# MAGIC
# MAGIC | スコアラー | 判定する内容 | 判定の方法 |
# MAGIC | --- | --- | --- |
# MAGIC | `Correctness` | 期待する事実が回答に含まれているか | LLM が判定する |
# MAGIC | `Guidelines` (polite) | 回答が丁寧語で書かれているか | 自分で書いた基準で LLM が判定する |
# MAGIC | `is_short` | 回答が200文字以内か | Python のコードで判定する |
# MAGIC
# MAGIC Free Edition はモデルを呼び出せる回数の上限が小さいので、1件ずつ順番に実行する設定にしています。終わるまで30秒ほどかかります。

# COMMAND ----------

import os
from mlflow.genai.scorers import Correctness, Guidelines, scorer

os.environ["MLFLOW_GENAI_EVAL_MAX_WORKERS"] = "1"
os.environ["MLFLOW_GENAI_EVAL_MAX_SCORER_WORKERS"] = "1"


# LLM を使わずにコードで判定できるものは、コードで書きます
@scorer
def is_short(outputs) -> bool:
    return len(outputs) <= 200


eval_data = [
    {
        "inputs": {"question": "返品はいつまでできますか?"},
        # 回答に含まれているべき事実。Correctness がこれを使って判定します
        "expectations": {"expected_facts": ["到着後14日以内なら返品できる"]},
    },
    {
        "inputs": {"question": "送料はいくらですか?"},
        "expectations": {"expected_facts": ["5,000円以上の注文は送料無料"]},
    },
    {
        "inputs": {"question": "支払い方法には何がありますか?"},
        "expectations": {"expected_facts": ["資料に記載がないため答えられない"]},
    },
]

results = mlflow.genai.evaluate(
    data=eval_data,
    predict_fn=answer,
    scorers=[
        Correctness(model=f"databricks:/{MODEL}"),
        Guidelines(
            name="polite",
            guidelines="回答は丁寧語で書かれていなければならない",
            model=f"databricks:/{MODEL}",
        ),
        is_short,
    ],
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## ステップ6: 評価の結果を読む
# MAGIC
# MAGIC 上のセルの出力の最後に「View evaluation results in MLflow」というボタンが出ます。ボタンを押すと、エクスペリメントの「評価ラン」の画面が開き、質問ごとに3つのスコアラーの判定が並びます。`Correctness` の列は、画面では「正確性」と表示されます。
# MAGIC
# MAGIC **画面で確かめる**
# MAGIC
# MAGIC - 不合格になったセルをクリックして、判定の理由を読む
# MAGIC - その理由に納得できるかを考える
# MAGIC
# MAGIC LLM が行う判定は、いつも正しいとは限りません。たとえば「です」で終わる回答は丁寧語ですが、`polite` が不合格にすることがあります。判定は、理由を読んで確かめながら使います。

# COMMAND ----------

# MAGIC %md
# MAGIC ## 発展: プロンプトを直して、もう一度評価する
# MAGIC
# MAGIC 時間がある方は、次の順で試してみてください。
# MAGIC
# MAGIC 1. ステップ2の `answer` のシステムプロンプトを書き換える (例: 「資料に書かれていないことは、分からないと答えてください」を足す)
# MAGIC 2. ステップ2のセルと、ステップ5のセルをもう一度実行する
# MAGIC 3. エクスペリメントの「評価ラン」の画面で、直す前と直した後のランを並べて比べる
# MAGIC
# MAGIC プロンプトを直すたびに同じ評価データで測り直すと、直したことで良くなったのか、別の質問で悪くなったのかが分かります。

# COMMAND ----------

# MAGIC %md
# MAGIC ## まとめ
# MAGIC
# MAGIC - `@mlflow.trace` と `autolog()` で、アプリの処理が段階ごとに記録される
# MAGIC - 回答がおかしいときは、トレースで検索の段階と LLM の段階を分けて確かめる
# MAGIC - 評価データとスコアラーを用意すると、複数の質問をまとめて判定できる
# MAGIC - LLM による判定は、理由を読んで確かめる
# MAGIC
# MAGIC 次に読むもの:
# MAGIC
# MAGIC - [Databricks Free EditionだけでLLMOpsのコアループを1周する](https://qiita.com/taka_yayoi/items/dbea1db0e651b9773d35)
# MAGIC - [LLM ジャッジを本番で使う前に、私が確認している5つのこと](https://qiita.com/taka_yayoi/items/5b3a0a0af91a2cf8ee47)
