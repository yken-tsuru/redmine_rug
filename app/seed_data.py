import httpx
import asyncio
from app.config import settings

async def seed():
    """
    Redmine REST API を使用して、テスト用のプロジェクトと
    ナレッジベース用の過去チケット3件を安全に作成（シード）します。
    """
    url = settings.redmine_url.rstrip("/")
    headers = {
        "X-Redmine-API-Key": settings.redmine_api_key,
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        # 1. プロジェクトの作成
        project_payload = {
            "project": {
                "name": "社内サポート・QA",
                "identifier": "support",
                "description": "RAGテスト用の社内サポートナレッジベースです。",
                "is_public": True
            }
        }
        print("Redmine API を介してプロジェクトを作成中...")
        r = await client.post(f"{url}/projects.json", json=project_payload, headers=headers)
        if r.status_code == 201:
            print("プロジェクト 'support' が正常に作成されました。")
        else:
            print(f"プロジェクト作成レスポンス: {r.status_code}, {r.text}")

        # 2. ナレッジチケットの作成
        issues = [
            {
                "issue": {
                    "project_id": "support",
                    "tracker_id": 3,  # サポートトラッカー
                    "subject": "社内Wi-Fi (Office-Secure) に接続できない",
                    "description": (
                        "iPhoneやAndroid端末から社内Wi-Fi「Office-Secure」に接続しようとすると、"
                        "パスワードエラーになります。正しいパスワードを入力しても繋がりません。\n\n"
                        "【解決策】\n社内Wi-Fiは端末のMACアドレス登録が必要です。接続できない場合は、"
                        "総務IT部門の「MACアドレス申請フォーム」からご自身の端末のMACアドレスを申請してください。"
                        "承認後、通常30分ほどで接続可能になります。"
                    )
                }
            },
            {
                "issue": {
                    "project_id": "support",
                    "tracker_id": 3,
                    "subject": "リモートワーク時にVPN (GlobalProtect) が認証エラーになる",
                    "description": (
                        "自宅からVPN接続（GlobalProtect）を試みると、「認証に失敗しました」という"
                        "エラーが表示され接続できません。\n\n"
                        "【解決策】\nMFA（多要素認証）アプリ（Microsoft Authenticator）での承認リクエストが"
                        "届かない、またはタイムアウトしたことが原因です。スマートフォンの通信環境を確認し、"
                        "アプリを開いた状態でVPNの接続ボタンを再度押してください。承認リクエストが届いたら、"
                        "「承認」をタップしてください。それでも解決しない場合は、アカウントロックの解除を"
                        "ヘルプデスクへ申請してください。"
                    )
                }
            },
            {
                "issue": {
                    "project_id": "support",
                    "tracker_id": 3,
                    "subject": "プリンター (RICOH-C6004) で印刷できない・オフラインになる",
                    "description": (
                        "プリンター一覧に複合機が表示されていますが、状態が「オフライン」になっており"
                        "印刷を実行しても印刷されません。\n\n"
                        "【解決策】\nプリンターのIPアドレス（192.168.11.200）への疎通を確認してください。"
                        "つながらない場合は、複合機本体の電源が主電源から入っているか（スリープモードではなく）"
                        "を確認し、それでも解消しない場合は、プリントサーバーの再起動が必要です。"
                        "IT部門（内線501）へ再起動を依頼してください。"
                    )
                }
            }
        ]

        for i, issue in enumerate(issues, 1):
            print(f"テストチケット {i} を作成中...")
            r = await client.post(f"{url}/issues.json", json=issue, headers=headers)
            if r.status_code == 201:
                created_id = r.json().get("issue", {}).get("id")
                print(f"チケット {i} が正常に作成されました (ID: {created_id})")
            else:
                print(f"チケット {i} の作成に失敗しました: {r.status_code}, {r.text}")

if __name__ == "__main__":
    asyncio.run(seed())
