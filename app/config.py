from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    """
    アプリケーションの全体設定を環境変数から読み込むためのクラスです。
    """
    # データベース接続設定
    database_url: str = Field(..., validation_alias="DATABASE_URL")
    
    # Redmine接続設定
    redmine_url: str = Field(..., validation_alias="REDMINE_URL")
    redmine_api_key: str = Field(..., validation_alias="REDMINE_API_KEY")
    
    # LLMプロバイダー設定 (openai, azure, gemini から選択)
    llm_provider: str = Field("openai", validation_alias="LLM_PROVIDER")
    
    # OpenAI API キー
    openai_api_key: Optional[str] = Field(None, validation_alias="OPENAI_API_KEY")
    
    # Azure OpenAI 設定
    azure_openai_api_key: Optional[str] = Field(None, validation_alias="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: Optional[str] = Field(None, validation_alias="AZURE_OPENAI_ENDPOINT")
    
    # Google Gemini API キー
    gemini_api_key: Optional[str] = Field(None, validation_alias="GEMINI_API_KEY")

    class Config:
        # .envファイルからの読み込みもサポート
        env_file = ".env"
        extra = "ignore"

# シングルトンインスタンスとして公開
settings = Settings()
