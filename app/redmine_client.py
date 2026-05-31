import httpx
from typing import Dict, Any, List, Optional
from app.config import settings

class RedmineClient:
    """
    httpx を用いた非同期の軽量カスタムRedmineクライアントです。
    外部ライブラリ（python-redmine等）に依存せず、生のREST APIを直接非同期で呼び出します。
    """
    def __init__(self, base_url: str = None, api_key: str = None):
        # 末尾のスラッシュを除去して統一
        self.base_url = (base_url or settings.redmine_url).rstrip("/")
        self.api_key = api_key or settings.redmine_api_key
        self.headers = {
            "X-Redmine-API-Key": self.api_key,
            "Content-Type": "application/json"
        }

    async def get_issue(self, issue_id: int) -> Dict[str, Any]:
        """
        指定されたIDのチケット詳細情報を取得します。
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"{self.base_url}/issues/{issue_id}.json"
            response = await client.get(url, headers=self.headers)
            response.raise_for_status()
            return response.json().get("issue", {})

    async def update_issue_notes(self, issue_id: int, notes: str) -> None:
        """
        指定されたIDのチケットに注記（コメント）を追加します。
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"{self.base_url}/issues/{issue_id}.json"
            payload = {
                "issue": {
                    "notes": notes
                }
            }
            response = await client.put(url, json=payload, headers=self.headers)
            response.raise_for_status()

    async def get_all_issues(
        self, 
        project_id: Optional[str] = None, 
        status_id: str = "*", 
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        過去のチケット一覧を取得します。RAGの初期データ格納や同期等に使用します。
        """
        async with httpx.AsyncClient(timeout=20.0) as client:
            url = f"{self.base_url}/issues.json"
            params = {
                "status_id": status_id,
                "limit": limit
            }
            if project_id:
                params["project_id"] = project_id

            response = await client.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            return response.json().get("issues", [])
