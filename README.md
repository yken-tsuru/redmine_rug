# Redmine RAG 自動回答システム 使い方ガイド

本システムは、Redmineに起票された新規チケットを検知し、過去のチケット事例（ナレッジベース）から類似情報を検索して自動で最適な回答案をコメント投稿するRAG（Retrieval-Augmented Generation）システムです。

以下に、ローカル環境でのシステム起動、シードデータの投入、ナレッジ同期、および動作検証の手順をまとめます。

---

## 1. システムの起動方法

Docker Compose を使用して、Redmine、PostgreSQL（pgvector搭載）、およびRAG（FastAPI）サーバーをバックグラウンドで起動します。

```bash
# コンテナの起動
docker compose up -d

# 起動状態の確認
docker compose ps
```

*   **Redmine Web UI**: [http://localhost:3000](http://localhost:3000) (デフォルトの管理者ID/PW: `admin` / `admin` ※初回ログイン時に変更要求があります)
*   **RAG API サーバー**: [http://localhost:8000](http://localhost:8000) (APIドキュメント: [http://localhost:8000/docs](http://localhost:8000/docs))

---

## 2. 初期設定・シードデータの投入

動作検証のために、テスト用プロジェクトの作成およびナレッジの元となる過去のトラブル解決チケットを投入します。

```bash
# テストプロジェクトと過去ナレッジ（チケット3件）の投入
docker exec redmine-rug-rag python -m app.seed_data
```

※ すでにプロジェクトが存在する場合はエラー（422）が表示されますが、チケットのみ追加されます。

---

## 3. ナレッジのベクトルDBへの同期

Redmine上のチケット情報を取得し、RAGサーバーのベクトルDB（PostgreSQL/pgvector）へ埋め込みデータとして同期します。

```bash
# ナレッジ同期の実行
curl -X POST http://localhost:8000/sync
```

同期が完了すると、`"total_chunks_inserted": 7` のような成功レスポンスが返ってきます。

---

## 4. 自動回答の検証方法

### 手順①：新規問い合わせチケットの起票（Redmine側）
APIキーを使って、Wi-Fi接続に関するトラブルの問い合わせチケットを新しく作成します。

```bash
curl -X POST http://localhost:3000/issues.json \
  -H "X-Redmine-API-Key: b25b96bab9d982b5a04e2c3ad0c3f48f5f7ac207" \
  -H "Content-Type: application/json" \
  -d '{
    "issue": {
      "project_id": "support",
      "tracker_id": 3,
      "subject": "新しいスマホを買ったが、社内Wi-Fiにつながらない",
      "description": "新しくiPhoneを購入したのですが、Office-SecureというWi-Fiのパスワードを入力してもエラーになって接続できません。どうすればよいでしょうか？"
    }
  }'
```
※ 返却されたレスポンスから、新しく作成されたチケットID（例: `8`）を確認します。

### 手順②：Webhookのシミュレーション（RAG側）
RAGサーバーのWebhookエンドポイントに対し、起票したチケットID（例: `8`）を指定してWebhookペイロードを送信します。

```bash
curl -X POST http://localhost:8000/webhook/redmine \
  -H "Content-Type: application/json" \
  -d '{
    "action": "opened",
    "issue": {
      "id": 8,
      "subject": "新しいスマホを買ったが、社内Wi-Fiにつながらない",
      "description": "新しくiPhoneを購入したのですが、Office-SecureというWi-Fiのパスワードを入力してもエラーになって接続できません。どうすればよいでしょうか？"
    }
  }'
```

### 手順③：動作と自動投稿コメントの確認
RAGサーバーのログで処理が正常終了（`[RAG SUCCESS]`）したことを確認した後、Redmineの該当チケットのコメント（注記）を確認します。

```bash
# RAGログの確認
docker compose logs -f rag-app

# 投稿されたコメント（ジャーナル）の取得・確認
curl -s "http://localhost:3000/issues/8.json?include=journals" \
  -H "X-Redmine-API-Key: b25b96bab9d982b5a04e2c3ad0c3f48f5f7ac207"
```

---

## 5. コンテナの停止方法

検証が終わったら、以下のコマンドでコンテナを停止・削除できます。

```bash
# コンテナの停止（データはボリュームに保持されます）
docker compose down
```
