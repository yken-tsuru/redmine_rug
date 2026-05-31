# FILEMAP.md - プロジェクトファイル構成マップ

本プロジェクトにおけるフォルダおよびファイルの構成と、それぞれの役割を簡潔にまとめています。開発が進むにつれて随時更新します。

---

## ファイルマップ

| ファイル名 / フォルダパス | 区分 | 機能概要（1ライン） |
| :--- | :--- | :--- |
| [prompt.md](file:///home/nebula/redmine-rug/prompt.md) | 要件・要望 | ユーザーから提示された本プロジェクトの最初の開発要望と役割定義。 |
| [ANTIGRAVITY.md](file:///home/nebula/redmine-rug/ANTIGRAVITY.md) | プロジェクト定義 | システムの構成案（アプローチA）、技術スタック、開発ロードマップ、運用ルールを定めた定義書。 |
| [FILEMAP.md](file:///home/nebula/redmine-rug/FILEMAP.md) | 管理用 | 本プロジェクトにおけるファイル・フォルダの構成と機能概要を整理・管理するマップ（本書）。 |
| [README.md](file:///home/nebula/redmine-rug/README.md) | 管理用・説明書 | システムの起動から初期設定、動作検証までの具体的な手順をまとめた使い方ガイド。 |
| [docker-compose.yml](file:///home/nebula/redmine-rug/docker-compose.yml) | インフラ環境 | テスト用Redmine、PostgreSQL (pgvector)、RAG用FastAPIサーバーを起動するDocker Compose設定。 |
| [Dockerfile](file:///home/nebula/redmine-rug/Dockerfile) | インフラ環境 | Python 3.12 をベースとしたRAGアプリケーションコンテナのビルド定義。 |
| [Dockerfile.redmine](file:///home/nebula/redmine-rug/Dockerfile.redmine) | インフラ環境 | Webhookプラグインと依存関係をプリインストールしたカスタムRedmineコンテナのビルド定義。 |
| [requirements.txt](file:///home/nebula/redmine-rug/requirements.txt) | 依存ライブラリ | FastAPI、httpx、pgvector、各種LLM SDKなど、RAGアプリに必要なPythonライブラリ定義。 |
| [app/main.py](file:///home/nebula/redmine-rug/app/main.py) | アプリケーション | RAGアプリケーション（FastAPI）のメインエントリーポイントとルーティング定義。 |
| [app/config.py](file:///home/nebula/redmine-rug/app/config.py) | アプリケーション | 環境変数（データベース接続、LLM APIキー、Redmine設定等）の読み込み管理。 |
| [app/redmine_client.py](file:///home/nebula/redmine-rug/app/redmine_client.py) | アプリケーション | `httpx` を利用した非同期の軽量カスタムRedmine APIクライアント。 |
| [app/db.py](file:///home/nebula/redmine-rug/app/db.py) | アプリケーション | `pgvector` を使用したベクトルデータベース (PostgreSQL) 接続・操作マネージャー。 |
| [app/llm.py](file:///home/nebula/redmine-rug/app/llm.py) | アプリケーション | OpenAI、Azure OpenAI、Google Gemini に対応したマルチLLMクライアント。 |
| [app/rag.py](file:///home/nebula/redmine-rug/app/rag.py) | アبيقاتーション | テキスト分割、RAG検索、LLM回答プロンプト生成を行うRAGエンジンの中核モジュール。 |
| [app/seed_data.py](file:///home/nebula/redmine-rug/app/seed_data.py) | アプリケーション | Redmine API を経由してテスト用プロジェクトおよびナレッジチケットを登録するシードスクリプト。 |
