FROM python:3.12-slim

# 作業ディレクトリの設定
WORKDIR /app

# 必要なシステムパッケージのインストール（コンパイル等に必要な最小限のもの）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# requirements.txt のコピーとライブラリインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ソースコードのコピー
COPY . .

# FastAPIアプリケーションの起動
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
