# ANTIGRAVITY.md - Redmine RAG 自動回答システム開発定義書

本プロジェクトにおける開発要件、システム構成、および開発ルールを定義します。開発進行にあたっては、常に本書の内容を指針として参照してください。

---

## 1. プロジェクト概要

*   **プロジェクト名**: Redmine RAG (Retrieval-Augmented Generation) 自動回答システム
*   **目的**: Redmineに蓄積された過去のチケット（問い合わせやトラブルシュート）をナレッジベース化し、生成AIを活用して新規チケットに対する最適な回答や類似ケースを自動で推薦する。
*   **ターゲット**: チケット起票者（エンドユーザー）およびサポート運用担当者。
*   **利用シーン**: 新規に問い合わせチケットが起票された際、過去の知見をもとにAIが自動で類似情報を検索し、回答案を提案する。

---

## 2. システム構成（アプローチA：Webhook＋自動コメント）

Redmine本体のコード変更を最小限に抑え、Pythonをベースとした外部RAGサービスを構築して連携します。

```mermaid
graph TD
    User[ユーザー] -->|1. 新規チケット起票| Redmine[Redmine (Docker)]
    Redmine -->|2. Webhook送信| API[Webhook受信サーバー FastAPI]
    API -->|3. タイトル/本文のベクトル化| Embedder[Embedding API OpenAI/Gemini]
    API -->|4. 類似検索 pgvector| DB[(PostgreSQL)]
    DB -->|5. 過去の類似データを返却| API
    API -->|6. プロンプト生成 & 問い合わせ| LLM[LLM API OpenAI/Azure/Gemini]
    LLM -->|7. 自動回答を生成| API
    API -->|8. コメント/注記を追加 httpx| Redmine
    Redmine -->|9. 自動回答の表示| User
```

### 技術スタック
*   **言語**: Python 3.12+ (非同期処理・型ヒントの活用)
*   **Webフレームワーク**: FastAPI
*   **RAG / LLMクライアント**:
    *   **LLM対応**: OpenAI API, Azure OpenAI, Google Gemini API を環境変数で切り替え可能とする設計。
    *   **Vector検索**: PostgreSQL の拡張機能 `pgvector` を使用。
*   **データベース**: PostgreSQL 16+ (Redmine用DBとベクトルDBを同一または個別のコンテナとして稼働)
*   **Redmine連携**: `httpx` ライブラリを使用した自作の軽量非同期Redmineクライアント（ライブラリの更新停止リスクを回避）。
*   **コンテナ環境**: Docker / Docker Compose
    *   ローカルテスト用Redmineコンテナ
    *   PostgreSQLコンテナ (pgvector導入済)
    *   RAGアプリケーションコンテナ

---

## 3. 開発ロードマップ

*   [ ] **フェーズ 1: Dockerテスト環境の構築**
    *   Docker Composeによる「Redmine + PostgreSQL + RAG用スケルトン」の立ち上げ
    *   RedmineのAPIアクセスキーやWebhookの動作検証環境の整備
*   [ ] **フェーズ 2: データ準備とベクトル化（pgvector）**
    *   `httpx` を用いたRedmineチケットデータ抽出モジュールの作成
    *   PostgreSQL (pgvector) への接続とデータインポート、ベクトル検索機能の実装
*   [ ] **フェーズ 3: マルチLLM対応とRAGエンジン構築**
    *   OpenAI, Azure, Gemini に対応した共通LLMクライアントの作成
    *   類似チケットをコンテキストとした回答生成プロンプトの実装
*   [ ] **フェーズ 4: Webhook受信サーバーの開発**
    *   FastAPIによるWebhookエンドポイントの作成
    *   新規チケット検知時の自動RAG検索・コメント追加フローの実装
*   [ ] **フェーズ 5: 統合テストとチューニング**
    *   ローカルDocker環境での一連の挙動（チケット起票 -> 自動回答追加）の確認と検証

---

## 4. プロジェクト運用ルール（最上位命令準拠）

1.  **成果物とコミュニケーションの日本語化**
    *   コード内のコメント、ドキュメント、コミットメッセージ、およびアシスタントの応答はすべて**日本語で簡潔に**記述すること。
2.  **検証の徹底**
    *   修正や機能追加を行った後は、単体テストや動作チェックなどの検証を必ず行うこと。
3.  **ファイルマップの維持**
    *   本プロジェクトで作成するファイルおよびフォルダの構成と概要をまとめた「ファイルマップ」を別途作成・更新し、開発の最適化を図る。
