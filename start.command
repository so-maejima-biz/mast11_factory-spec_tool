#!/bin/bash
# ===========================================
# Factory Spec Converter 起動スクリプト
# ダブルクリックで実行できます
# ===========================================

# スクリプトのディレクトリに移動
cd "$(dirname "$0")"

echo "========================================"
echo "  Factory Spec Converter を起動します"
echo "========================================"
echo ""

# Python3 の確認
if ! command -v python3 &> /dev/null; then
    echo "[エラー] Python3 がインストールされていません"
    echo ""
    echo "以下の手順でインストールしてください:"
    echo "1. https://www.python.org/downloads/ にアクセス"
    echo "2. 「Download Python 3.x.x」をクリック"
    echo "3. ダウンロードしたファイルを開いてインストール"
    echo ""
    echo "インストール後、このファイルを再度ダブルクリックしてください"
    echo ""
    read -p "Enterキーで終了..."
    exit 1
fi

echo "[OK] Python3 が見つかりました: $(python3 --version)"

# 仮想環境の確認・作成
if [ ! -d "venv" ]; then
    echo ""
    echo "[初回セットアップ] 仮想環境を作成しています..."
    python3 -m venv venv

    if [ $? -ne 0 ]; then
        echo "[エラー] 仮想環境の作成に失敗しました"
        read -p "Enterキーで終了..."
        exit 1
    fi
    echo "[OK] 仮想環境を作成しました"

    # 仮想環境を有効化
    source venv/bin/activate

    echo ""
    echo "[初回セットアップ] 必要なパッケージをインストールしています..."
    echo "（初回は数分かかる場合があります）"
    pip install --upgrade pip > /dev/null 2>&1
    pip install -r requirements.txt

    if [ $? -ne 0 ]; then
        echo "[エラー] パッケージのインストールに失敗しました"
        read -p "Enterキーで終了..."
        exit 1
    fi
    echo "[OK] パッケージをインストールしました"
else
    echo "[OK] 仮想環境が見つかりました"
    source venv/bin/activate
fi

echo ""
echo "========================================"
echo "  アプリを起動しています..."
echo "  ブラウザが自動的に開きます"
echo "  終了するにはこのウィンドウを閉じてください"
echo "========================================"
echo ""
echo "[起動中] しばらくお待ちください..."
echo ""

# Streamlit 起動（テレメトリ無効化、ブラウザ自動オープン）
streamlit run app/Factory_Spec_Converter.py \
    --server.headless false \
    --browser.gatherUsageStats false \
    2>&1 | while read line; do
        # 英語メッセージを日本語に変換
        echo "$line" | sed \
            -e 's/You can now view your Streamlit app in your browser/ブラウザでアプリが開きます/' \
            -e 's/Local URL:/ローカルURL:/' \
            -e 's/Network URL:/ネットワークURL:/' \
            -e 's/Collecting usage statistics/使用統計を収集中/' \
            -e 's/To deactivate/無効化するには/'
    done
