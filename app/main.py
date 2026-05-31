from fastapi import FastAPI, BackgroundTasks, HTTPException
from app.rag import RAGManager
from app.redmine_client import RedmineClient
from typing import Dict, Any

app = FastAPI(
    title="Redmine RAG Automatic Answer System",
    description="RedmineのWebhookを検知し、pgvectorと生成AIを用いて過去のナレッジから自動回答を生成するシステム",
    version="0.1.0"
)

# RAG マネージャーと Redmine クライアントを初期化
rag_manager = RAGManager()
redmine_client = RedmineClient()

async def process_rag_and_comment(issue_id: int) -> None:
    """
    RAG による類似回答の生成と、Redmine チケットへの自動コメント投稿を
    非同期のバックグラウンドタスクとして実行します。
    """
    try:
        # RAG を走らせて回答の下書きを生成
        answer = await rag_manager.generate_rag_answer(issue_id)
        # 生成した回答を Redmine のチケット注記（コメント）として投稿
        await redmine_client.update_issue_notes(issue_id, answer)
        print(f"[RAG SUCCESS] チケット #{issue_id} に対する自動回答の追加が成功しました。")
    except Exception as e:
        # 本番運用時はロガー等で出力します
        print(f"[RAG ERROR] チケット #{issue_id} の自動回答生成中にエラーが発生しました: {str(e)}")

@app.get("/")
async def read_root():
    """
    システムの稼働ステータスを確認するためのヘルスチェック用エンドポイントです。
    """
    return {
        "status": "healthy",
        "message": "Redmine RAG Automatic Answer System is running."
    }

@app.post("/webhook/redmine")
async def redmine_webhook(payload: Dict[str, Any], background_tasks: BackgroundTasks):
    """
    Redmine からの Webhook 通知を受信し、自動回答処理をバックグラウンドで開始します。
    チケット起票時(opened)のみトリガーされます。
    """
    print(f"[DEBUG PAYLOAD] Received: {payload}")
    
    # Webhookプラグイン仕様により全体が "payload" キーに包まれている場合は中身を展開
    if "payload" in payload and isinstance(payload["payload"], dict):
        payload = payload["payload"]

    # ペイロードからチケットIDを安全に抽出
    issue_id = None
    issue_data = payload.get("issue", {})
    if isinstance(issue_data, dict):
        issue_id = issue_data.get("id")
    
    if not issue_id and "issue_id" in payload:
        issue_id = payload.get("issue_id")

    if not issue_id:
        return {"status": "ignored", "message": "ペイロードにチケットID (issue.id) が見つかりません。"}

    # Webhook のアクション（起票/作成）を確認
    action = payload.get("action")
    # Webhookプラグインの仕様に合わせて、新規作成(opened/created)イベント、またはactionパラメータ自体が無い場合に処理
    if action and action not in ("opened", "created"):
        return {"status": "ignored", "message": f"アクション '{action}' は処理対象外です（チケット起票時のみ実行します）。"}

    # 重いLLM/DB処理でRedmineへのレスポンスがタイムアウトしないよう、FastAPIのバックグラウンドタスクとして実行
    background_tasks.add_task(process_rag_and_comment, issue_id)

    return {
        "status": "processing",
        "message": f"チケット #{issue_id} に対するRAG自動回答プロセスをバックグラウンドで開始しました。"
    }

@app.post("/sync")
async def sync_knowledge_base():
    """
    Redmine から過去のすべてのチケット/ナレッジデータを取得し、
    ベクトル埋め込みを生成して PostgreSQL ベクトルDBへ同期（再構築）します。
    """
    try:
        total_chunks = await rag_manager.sync_redmine_to_vector_db()
        return {
            "status": "success",
            "message": "ナレッジデータベースの同期が正常に完了しました。",
            "total_chunks_inserted": total_chunks
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"ナレッジデータベースの同期中にエラーが発生しました: {str(e)}"
        )
