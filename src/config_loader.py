"""
config_loader.py
================
設定ファイルの読み込みを一元管理するモジュール。

全ての設定ファイルは config/ ディレクトリから読み込む。
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class AppConfig:
    """アプリケーション設定"""
    cn_en_mapping: dict[str, str] = field(default_factory=dict)
    parts_master: list[dict] = field(default_factory=list)
    color_mapping: dict[str, dict] = field(default_factory=dict)
    tpg_codes: dict[str, str] = field(default_factory=dict)
    supplier_mapping: dict[str, str] = field(default_factory=dict)
    section_anchors: dict[str, int] = field(default_factory=dict)
    metadata_template: dict[str, int] = field(default_factory=dict)


class ConfigLoader:
    """設定ファイルローダー"""

    def __init__(self, config_dir: str | Path):
        self.config_dir = Path(config_dir)
        self._cache: dict[str, Any] = {}

    def _load_json(self, filename: str, remove_comments: bool = True) -> dict | list:
        """
        JSONファイルを読み込む。

        Args:
            filename: ファイル名（config_dir からの相対パス）
            remove_comments: _comment で始まるキーを除去するか

        Returns:
            読み込んだデータ
        """
        # キャッシュチェック
        cache_key = f"{filename}:{remove_comments}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        path = self.config_dir / filename
        if not path.exists():
            return {} if filename.endswith(".json") else []

        with open(path, encoding="utf-8") as f:
            data = json.load(f)

        # _comment キーを除去
        if remove_comments and isinstance(data, dict):
            data = {k: v for k, v in data.items() if not k.startswith("_")}

        self._cache[cache_key] = data
        return data

    def load_cn_en_mapping(self) -> dict[str, str]:
        """中国語→英語 部品名マッピングを読み込む（parts_masterから生成）"""
        # 新構造: parts_master.json の parts から cn_names -> en_name を生成
        data = self._load_json("parts_master.json")
        parts = data.get("parts", data.get("parts_master", []))

        cn_en = {}
        for part in parts:
            en_name = part.get("en_name", "")
            cn_names = part.get("cn_names", [])
            for cn in cn_names:
                cn_en[cn] = en_name

        return cn_en

    def load_parts_master(self) -> list[dict]:
        """部品マスタを読み込む"""
        data = self._load_json("parts_master.json")
        # 新構造: "parts" キー、旧構造: "parts_master" キー
        parts = data.get("parts", data.get("parts_master", []))
        # _comment を含む部品を除外
        return [p for p in parts if not any(k.startswith("_") for k in p.keys())]

    def load_color_mapping(self) -> dict[str, dict]:
        """色マッピングを読み込む"""
        return self._load_json("color_mapping.json")

    def load_tpg_codes(self) -> dict[str, str]:
        """TPGコード辞書を読み込む"""
        return self._load_json("tpg_codes.json")

    def load_supplier_mapping(self) -> dict[str, str]:
        """サプライヤー名マッピングを読み込む"""
        return self._load_json("supplier_mapping.json")

    def load_section_anchors(self) -> dict[str, int]:
        """セクションアンカーを読み込む"""
        data = self._load_json("parts_master.json")
        return data.get("section_anchors", {})

    def load_metadata_template(self) -> dict[str, int]:
        """メタデータテンプレートを読み込む"""
        data = self._load_json("parts_master.json")
        return data.get("metadata_template", {})

    def load_all(self) -> AppConfig:
        """全ての設定を読み込む"""
        return AppConfig(
            cn_en_mapping=self.load_cn_en_mapping(),
            parts_master=self.load_parts_master(),
            color_mapping=self.load_color_mapping(),
            tpg_codes=self.load_tpg_codes(),
            supplier_mapping=self.load_supplier_mapping(),
            section_anchors=self.load_section_anchors(),
            metadata_template=self.load_metadata_template()
        )

    def clear_cache(self):
        """キャッシュをクリア"""
        self._cache.clear()

    def save_parts_master(self, parts: list[dict]) -> None:
        """
        部品マスタをJSONファイルに保存する。

        Args:
            parts: 保存する部品リスト
        """
        path = self.config_dir / "parts_master.json"

        # 既存のデータを読み込んで、partsだけ更新
        if path.exists():
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {}

        data["parts"] = parts

        # コメントがなければ追加
        if "_comment" not in data:
            data["_comment"] = "Parts Master - 部品マスタ（cn_names統合版）"

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # キャッシュをクリア
        self.clear_cache()

    def save_color_mapping(self, color_mapping: dict[str, dict]) -> None:
        """
        色マッピングをJSONファイルに保存する。

        Args:
            color_mapping: 保存する色マッピング辞書
        """
        path = self.config_dir / "color_mapping.json"

        # コメントを追加
        data = {"_comment": "中国語色名 → 英語色名の変換辞書"}
        data.update(color_mapping)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # キャッシュをクリア
        self.clear_cache()

    def save_tpg_codes(self, tpg_codes: dict[str, str]) -> None:
        """
        TPGコード辞書をJSONファイルに保存する。

        Args:
            tpg_codes: 保存するTPGコード辞書
        """
        path = self.config_dir / "tpg_codes.json"

        # コメントを追加し、コード順にソート
        data = {"_comment": "TPG/TCX/TPXコード → 色名の変換辞書（コード順）"}
        # コード順にソート
        sorted_codes = dict(sorted(tpg_codes.items()))
        data.update(sorted_codes)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # キャッシュをクリア
        self.clear_cache()


# シングルトンインスタンス（デフォルトパス用）
_default_loader: ConfigLoader | None = None


def get_config_loader(config_dir: str | Path = None) -> ConfigLoader:
    """
    ConfigLoaderインスタンスを取得する。

    Args:
        config_dir: 設定ディレクトリパス。Noneの場合はデフォルト（project/config）を使用

    Returns:
        ConfigLoader インスタンス
    """
    global _default_loader

    if config_dir is None:
        if _default_loader is None:
            default_dir = Path(__file__).parent.parent / "config"
            _default_loader = ConfigLoader(default_dir)
        return _default_loader

    return ConfigLoader(config_dir)
