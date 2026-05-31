import psycopg
from pgvector.psycopg import register_vector
from app.config import settings
from typing import List, Dict, Any

class DBManager:
    """
    PostgreSQL (pgvector拡張機能付) データベースの接続および操作を管理するクラスです。
    """
    def __init__(self, dsn: str = None):
        self.dsn = dsn or settings.database_url

    def get_connection(self, register: bool = True):
        """
        データベースの接続を取得し、pgvector の拡張データ型を psycopg 3 に登録します。
        register=True で且つ vector 拡張が存在する場合に登録を実行します。
        """
        conn = psycopg.connect(self.dsn)
        if register:
            try:
                register_vector(conn)
            except Exception:
                # 拡張機能が未作成の場合は登録をスキップ
                pass
        return conn

    def get_embedding_dimension(self) -> int:
        """
        設定された LLM プロバイダーに基づき、対応する Embedding ベクトルの次元数を返します。
        - OpenAI / Azure OpenAI (text-embedding-3-small) : 1536 次元
        - Google Gemini (gemini-embedding-001)           : 3072 次元
        """
        provider = settings.llm_provider.lower()
        if provider == "gemini":
            return 3072
        else:
            return 1536

    def init_db(self) -> None:
        """
        データベースの初期セットアップを行います。
        pgvector 拡張機能を有効にし、ナレッジチャンク用のテーブルとインデックスを作成します。
        """
        # 1. 最初は pgvector を登録せずに接続し、拡張機能を有効化します
        with self.get_connection(register=False) as conn:
            with conn.cursor() as cur:
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                conn.commit()

        # 2. 拡張機能の有効化後、pgvector を登録してテーブル・インデックスを作成します
        dim = self.get_embedding_dimension()
        with self.get_connection(register=True) as conn:
            with conn.cursor() as cur:
                # 異なる次元数に対応するため、既存の古い定義のテーブルがあれば削除して再作成する
                cur.execute("DROP TABLE IF EXISTS knowledge_chunks CASCADE;")
                # テーブル作成
                # vector(dim) を使用して指定された次元数のベクトルカラムを定義します
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS knowledge_chunks (
                        id SERIAL PRIMARY KEY,
                        source_type VARCHAR(50) NOT NULL, -- 'issue' や 'wiki' など
                        source_id INT NOT NULL,          -- Redmine側でのID
                        title TEXT NOT NULL,             -- チケットのタイトルなど
                        content TEXT NOT NULL,           -- 分割された本文（チャンク）
                        embedding vector({dim}),         -- 埋め込みベクトル
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    );
                """)
                
                # HNSW インデックスの作成 (テスト規模では不要であり、2000次元制限エラーを回避するためコメントアウトします)
                # cur.execute("""
                #     CREATE INDEX IF NOT EXISTS knowledge_chunks_embedding_idx 
                #     ON knowledge_chunks USING hnsw (embedding vector_cosine_ops);
                # """)
                conn.commit()

    def insert_chunk(
        self, 
        source_type: str, 
        source_id: int, 
        title: str, 
        content: str, 
        embedding: List[float]
    ) -> None:
        """
        チャンク化されたナレッジデータとベクトルデータをデータベースに保存します。
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO knowledge_chunks (source_type, source_id, title, content, embedding)
                    VALUES (%s, %s, %s, %s, %s);
                """, (source_type, source_id, title, content, embedding))
                conn.commit()

    def clear_chunks(self) -> None:
        """
        全チャンクデータをクリアします（再構築やデータ同期用）。
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("TRUNCATE TABLE knowledge_chunks CASCADE;")
                conn.commit()

    def search_similar(self, query_embedding: List[float], limit: int = 3) -> List[Dict[str, Any]]:
        """
        クエリのベクトルとコサイン類似度が近い順に上位のデータを検索します。
        pgvector の `<=>` 演算子はコサイン距離を計算するため、昇順でソートします。
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                # 1 - コサイン距離 でコサイン類似度スコアを算出します
                cur.execute("""
                    SELECT source_type, source_id, title, content, 1 - (embedding <=> %s::vector) AS similarity
                    FROM knowledge_chunks
                    ORDER BY embedding <=> %s::vector
                    LIMIT %s;
                """, (query_embedding, query_embedding, limit))
                
                rows = cur.fetchall()
                results = []
                for row in rows:
                    results.append({
                        "source_type": row[0],
                        "source_id": row[1],
                        "title": row[2],
                        "content": row[3],
                        "similarity": float(row[4])
                    })
                return results
