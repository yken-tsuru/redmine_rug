from app.db import DBManager
from app.llm import LLMClient
from app.redmine_client import RedmineClient
from typing import List, Dict, Any

class RAGManager:
    """
    RAG (検索拡張生成) システムのコアプロセスを統合管理するクラスです。
    Redmine からのデータ同期、ベクトルの生成、類似検索、プロンプト生成、回答生成を担当します。
    """
    def __init__(self):
        self.db = DBManager()
        self.llm = LLMClient()
        self.redmine = RedmineClient()

    def split_text(self, text: str, max_chars: int = 1000, overlap: int = 100) -> List[str]:
        """
        長いテキストを意味のある適切な長さのチャンク（断片）に分割します。
        """
        if len(text) <= max_chars:
            return [text]
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + max_chars
            chunks.append(text[start:end])
            start += max_chars - overlap
        return chunks

    async def sync_redmine_to_vector_db(self) -> int:
        """
        Redmine に登録されている過去のチケットからデータを抽出し、
        すべてベクトル化して PostgreSQL ベクトルDBに格納（初期化・同期）します。
        """
        # ベクトルDBテーブルの初期化とデータクリア
        self.db.init_db()
        self.db.clear_chunks()

        # チケット全件を取得 (limit 100)
        issues = await self.redmine.get_all_issues()
        total_chunks = 0

        for issue in issues:
            issue_id = issue.get("id")
            title = issue.get("subject", "")
            description = issue.get("description", "") or ""
            status = issue.get("status", {})
            
            # ナレッジ品質向上のためのフィルタリング
            is_closed = status.get("is_closed", False) or status.get("name") in ("解決", "終了", "Closed", "Resolved")
            has_solution = "【解決策】" in description
            
            # 未解決で、かつ「【解決策】」の記載もないチケットはナレッジベースから除外（スキップ）
            if not (is_closed or has_solution):
                print(f"[RAG SYNC] チケット #{issue_id} '{title}' は未解決/解決策未記載のため同期をスキップします。")
                continue
                
            # チケットの重要情報を1つのナレッジテキストとして統合
            full_text = f"チケットID: #{issue_id}\nタイトル: {title}\n説明:\n{description}"
            
            # テキストをチャンク分割
            chunks = self.split_text(full_text, max_chars=1200, overlap=150)
            
            for chunk in chunks:
                # 埋め込みベクトルの生成
                embedding = self.llm.get_embedding(chunk)
                
                # ベクトルDBへ挿入
                self.db.insert_chunk(
                    source_type="issue",
                    source_id=issue_id,
                    title=title,
                    content=chunk,
                    embedding=embedding
                )
                total_chunks += 1

        return total_chunks

    async def generate_rag_answer(self, new_issue_id: int) -> str:
        """
        新しく起票されたチケットのIDを元に類似ナレッジを検索し、
        過去の知見をコンテキストに含めた自動推薦回答を生成します。
        """
        # 1. 新規に起票されたチケットの詳細を取得
        issue = await self.redmine.get_issue(new_issue_id)
        title = issue.get("subject", "")
        description = issue.get("description", "") or ""
        
        # 検索用クエリの作成
        query_text = f"タイトル: {title}\n説明: {description}"
        
        # 2. クエリのベクトル化
        query_embedding = self.llm.get_embedding(query_text)
        
        # 3. ベクトルDBから類似チケットを検索 (上位3件)
        similar_docs = self.db.search_similar(query_embedding, limit=3)
        
        # 類似データがない場合のハンドリング
        if not similar_docs:
            return (
                "🤖 **AI自動回答アシスタント**\n\n"
                "類似する過去のナレッジやチケットが見つかりませんでした。"
                "ナレッジベースが初期化されていないか、過去に類似例がない可能性があります。"
            )

        # 4. LLMに渡すコンテキスト（文脈データ）の組み立て
        context_parts = []
        for i, doc in enumerate(similar_docs, 1):
            context_parts.append(
                f"【類似チケット案 {i} (コサイン類似度スコア: {doc['similarity']:.3f})】\n"
                f"チケットリンク: #{doc['source_id']}\n"
                f"タイトル: {doc['title']}\n"
                f"ナレッジ内容:\n{doc['content']}\n"
            )
        context = "\n".join(context_parts)
        
        # 5. システム役割の定義
        system_instruction = (
            "あなたはRedmineに蓄積された過去のQ&Aやトラブルシューティングデータを活用して、"
            "新規の問い合わせに対して的確に回答するシステムエンジニアのエキスパートAIです。\n"
            "与えられた【類似チケット案】の内容をベースに、起票された新規チケットに対する解決のヒントや、"
            "参考になる類似チケットへの言及を含めた回答（注記）の下書きを日本語で作成してください。\n"
            "丁寧かつ論理的にわかりやすい説明をし、不確かな憶測ではなく、提供された参考情報に基づいた回答を心がけてください。"
        )
        
        # 6. 生成用の最終プロンプトの構築
        prompt = f"""
以下は新しく起票されたチケット情報です。

--- 新規チケット ---
チケットID: #{new_issue_id}
タイトル: {title}
説明:
{description}

以下はシステムが過去のナレッジから自動検索した、類似する過去のトラブルや解決策の情報です。
これらを解決の参考材料として活用してください。

--- 過去のナレッジ（類似チケット） ---
{context}

--- 回答作成の指示 ---
上記の「過去のナレッジ」を参考にして、この新規チケットの問い合わせを解決するための自動推薦回答を作成してください。
フォーマットは以下のように整えて出力してください：

🤖 **AI自動推薦回答アシスタント**

新しく起票されたチケットに関して、過去のナレッジデータベースから類似の解決事例を見つけました。以下の情報が解決の参考になる可能性があります。

### 📌 参考となる過去のチケット
*   **チケット #{similar_docs[0]['source_id']}**: {similar_docs[0]['title']} (類似度: {similar_docs[0]['similarity']:.2f})

### 💡 解決の提案・アプローチ
（ここに過去の事例をベースにした具体的な解決策やヒントを記述）
"""
        
        # 7. LLMによる回答生成の実行
        answer = self.llm.generate_answer(prompt, system_instruction)
        return answer
