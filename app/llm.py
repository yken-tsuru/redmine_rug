import openai
from google import genai
from app.config import settings
from typing import List

class LLMClient:
    """
    OpenAI, Azure OpenAI, Google Gemini を抽象化し、
    共通のインターフェースでテキスト生成とベクトル化（Embedding）を行うためのクライアントです。
    """
    def __init__(self, provider: str = None):
        self.provider = (provider or settings.llm_provider).lower()
        self._init_client()

    def _init_client(self) -> None:
        """
        設定されたプロバイダーに応じて対応するSDKクライアントを初期化します。
        """
        if self.provider == "openai":
            if not settings.openai_api_key:
                raise ValueError("OPENAI_API_KEY が環境変数に設定されていません。")
            self.openai_client = openai.OpenAI(api_key=settings.openai_api_key)
        elif self.provider == "azure":
            if not settings.azure_openai_api_key or not settings.azure_openai_endpoint:
                raise ValueError("AZURE_OPENAI_API_KEY または AZURE_OPENAI_ENDPOINT が設定されていません。")
            self.openai_client = openai.AzureOpenAI(
                api_key=settings.azure_openai_api_key,
                api_version="2024-02-01",
                azure_endpoint=settings.azure_openai_endpoint
            )
        elif self.provider == "gemini":
            if not settings.gemini_api_key:
                raise ValueError("GEMINI_API_KEY が環境変数に設定されていません。")
            # 最新の google-genai SDK を使用
            self.gemini_client = genai.Client(api_key=settings.gemini_api_key)
        elif self.provider == "mock":
            # テスト検証用のモックプロバイダー
            pass
        else:
            raise ValueError(f"サポートされていないLLMプロバイダーです: {self.provider}")

    def get_embedding(self, text: str) -> List[float]:
        """
        指定されたテキストの埋め込みベクトル（Embedding）を生成します。
        """
        if not text.strip():
            dim = self.get_embedding_dimension()
            return [0.0] * dim

        if self.provider in ("openai", "azure"):
            # OpenAI / Azure では text-embedding-3-small (1536次元) を使用
            response = self.openai_client.embeddings.create(
                input=[text],
                model="text-embedding-3-small"
            )
            return response.data[0].embedding
        elif self.provider == "gemini":
            # Gemini で現在有効な gemini-embedding-001 (768次元) を使用
            response = self.gemini_client.models.embed_content(
                model="gemini-embedding-001",
                contents=text
            )
            return response.embeddings[0].values
        elif self.provider == "mock":
            # テスト用の疑似決定論的ベクトル生成 (同じテキストなら同じベクトルを返す)
            dim = self.get_embedding_dimension()
            # 文字列ハッシュをシード値のように使って簡単な規則的数値を生成
            seed = sum(ord(c) for c in text)
            vector = []
            for i in range(dim):
                val = ((seed + i * 31) % 1000) / 1000.0
                vector.append(val)
            return vector

    def generate_answer(self, prompt: str, system_instruction: str = None) -> str:
        """
        プロンプトとシステム指示（オプション）に基づいて、LLMで回答を生成します。
        """
        if self.provider in ("openai", "azure"):
            # 標準モデルとして gpt-4o を使用 (Azureの場合はデプロイ名)
            messages = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})

            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=messages,
                temperature=0.2  # 精度向上のため、創造性を抑えて確実な回答をする設定
            )
            return response.choices[0].message.content
        elif self.provider == "gemini":
            # Gemini では最新 of gemini-1.5-flash を標準として使用
            config = {}
            if system_instruction:
                # システム指示は config の system_instruction キーで渡します
                config["system_instruction"] = system_instruction
            
            # APIパラメーター調整 (低温設定)
            config["temperature"] = 0.2

            response = self.gemini_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=config
            )
            return response.text
        elif self.provider == "mock":
            # プロンプトのコンテキストから類似チケットの情報を動的にパースして回答を合成するインテリジェント・モック
            import re
            
            # 【類似チケット案 1 ...】セクションを正規表現で抽出
            match_doc = re.search(
                r'【類似チケット案 1 \(コサイン類似度スコア: (.*?)\)】\s*チケットリンク: #(.*?)\s*タイトル: (.*?)\nナレッジ内容:\n(.*?)(\n\n【|\n---|$)', 
                prompt, 
                re.DOTALL
            )
            
            if match_doc:
                score = match_doc.group(1).strip()
                source_id = match_doc.group(2).strip()
                title_text = match_doc.group(3).strip()
                content_text = match_doc.group(4).strip()
                
                # コンテンツ内の「【解決策】」部分を取り出す
                solution = ""
                if "【解決策】" in content_text:
                    solution = content_text.split("【解決策】")[1].strip()
                else:
                    # キーワードがない場合は後半部分を抽出
                    solution = content_text.strip()
                
                try:
                    score_val = float(score)
                    score_str = f"{score_val:.2f}"
                except:
                    score_str = score
                
                return (
                    f"🤖 **AI自動推薦回答アシスタント (MOCK - DYNAMIC)**\n\n"
                    f"新しく起票されたチケットに関して、過去のナレッジデータベースから類似の解決事例を見つけました。以下の情報が解決の参考になる可能性があります。\n\n"
                    f"### 📌 参考となる過去のチケット\n"
                    f"*   **チケット #{source_id}**: {title_text} (類似度: {score_str})\n\n"
                    f"### 💡 解決の提案・アプローチ\n"
                    f"{solution}"
                )
            else:
                # パース失敗時のフォールバック（Wi-Fi）
                return (
                    "🤖 **AI自動推薦回答アシスタント (MOCK - FALLBACK)**\n\n"
                    "新しく起票されたチケットに関して、過去のナレッジデータベースから類似の解決事例を見つけました。以下の情報が解決の参考になる可能性があります。\n\n"
                    "### 📌 参考となる過去のチケット\n"
                    "*   **チケット #1**: 社内Wi-Fi (Office-Secure) に接続できない (類似度: 0.88)\n\n"
                    "### 💡 解決の提案・アプローチ\n"
                    "社内Wi-Fiは端末のMACアドレス登録が必要です。総務IT部門の「MACアドレス申請フォーム」から申請してください。"
                )

    def get_embedding_dimension(self) -> int:
        """
        現在のプロバイダーに対応するベクトル次元数を取得します。
        """
        if self.provider == "gemini":
            return 3072
        else:
            return 1536
