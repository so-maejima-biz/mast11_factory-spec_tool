"""
build_dictionary.py
===================
factory_spec の中国語部品名を Parts Master の英語名にマッチングする。

マッチング優先順位:
1. 完全一致（CN-EN辞書）
2. 正規化一致（空白・記号除去）
3. Fuzzy マッチ（rapidfuzz）
4. LLM補完（Ollama、オプション、デフォルトOFF）

設計方針:
- LLM補完はオプション機能、デフォルトOFF
- confidence閾値を設定可能
- LLMが使えない環境でも必ず変換が完走する
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rapidfuzz import fuzz, process

# LLM関連は条件付きインポート
try:
    import requests
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False


@dataclass
class MatchResult:
    """マッチング結果"""
    cn_name: str
    en_name: str
    confidence: float
    match_type: str  # "exact", "normalized", "fuzzy", "llm", "unknown"
    section: str | None = None
    order: int | None = None
    uom: str | None = None
    row_in_template: int | None = None


class PartsMatcher:
    """
    部品名マッチングエンジン

    Args:
        cn_en_mapping: 中国語-英語マッピング辞書
        parts_master: Parts Master リスト
        fuzzy_threshold: Fuzzy マッチの閾値（0-100）
        use_llm: LLM補完を使用するか（デフォルト: False）
        llm_url: Ollama API URL
        llm_model: 使用するモデル名
        llm_confidence_threshold: LLMマッチの最低confidence（デフォルト: 0.7）
    """

    def __init__(
        self,
        cn_en_mapping: dict[str, str],
        parts_master: list[dict],
        fuzzy_threshold: float = 80.0,
        use_llm: bool = False,  # デフォルトOFF
        llm_url: str = "http://localhost:11434/api/generate",
        llm_model: str = "qwen2.5:7b",
        llm_confidence_threshold: float = 0.7
    ):
        self.cn_en_mapping = cn_en_mapping
        self.parts_master = parts_master
        self.fuzzy_threshold = fuzzy_threshold
        self.use_llm = use_llm and HAS_REQUESTS
        self.llm_url = llm_url
        self.llm_model = llm_model
        self.llm_confidence_threshold = llm_confidence_threshold

        # 英語名のリスト（Fuzzyマッチ用）
        self.en_names = [p["en_name"] for p in parts_master]

        # 英語名 -> 部品情報のマップ
        self.en_to_part = {p["en_name"]: p for p in parts_master}

        # 中国語名の正規化キャッシュ
        self._normalized_cache = {}

    def _normalize(self, text: str) -> str:
        """テキストを正規化（空白・記号除去）"""
        if text in self._normalized_cache:
            return self._normalized_cache[text]

        # 空白除去、全角半角統一
        normalized = re.sub(r"\s+", "", text)
        normalized = normalized.replace("（", "(").replace("）", ")")
        normalized = normalized.lower()

        self._normalized_cache[text] = normalized
        return normalized

    def _match_exact(self, cn_name: str) -> MatchResult | None:
        """完全一致マッチ"""
        if cn_name in self.cn_en_mapping:
            en_name = self.cn_en_mapping[cn_name]
            part = self.en_to_part.get(en_name, {})
            return MatchResult(
                cn_name=cn_name,
                en_name=en_name,
                confidence=1.0,
                match_type="exact",
                section=part.get("section"),
                order=part.get("order"),
                uom=part.get("uom"),
                row_in_template=part.get("row_in_template")
            )
        return None

    def _match_normalized(self, cn_name: str) -> MatchResult | None:
        """正規化後の一致マッチ"""
        normalized_cn = self._normalize(cn_name)

        for orig_cn, en_name in self.cn_en_mapping.items():
            if self._normalize(orig_cn) == normalized_cn:
                part = self.en_to_part.get(en_name, {})
                return MatchResult(
                    cn_name=cn_name,
                    en_name=en_name,
                    confidence=0.95,
                    match_type="normalized",
                    section=part.get("section"),
                    order=part.get("order"),
                    uom=part.get("uom"),
                    row_in_template=part.get("row_in_template")
                )
        return None

    def _match_fuzzy(self, cn_name: str) -> MatchResult | None:
        """Fuzzyマッチ（英語名との類似度）"""
        # 中国語名から推測できる英語名のリスト
        cn_names_list = list(self.cn_en_mapping.keys())

        if not cn_names_list:
            return None

        # 中国語名同士でFuzzyマッチ
        result = process.extractOne(
            cn_name,
            cn_names_list,
            scorer=fuzz.ratio
        )

        if result and result[1] >= self.fuzzy_threshold:
            matched_cn = result[0]
            en_name = self.cn_en_mapping[matched_cn]
            part = self.en_to_part.get(en_name, {})

            return MatchResult(
                cn_name=cn_name,
                en_name=en_name,
                confidence=result[1] / 100.0,
                match_type="fuzzy",
                section=part.get("section"),
                order=part.get("order"),
                uom=part.get("uom"),
                row_in_template=part.get("row_in_template")
            )
        return None

    def _match_llm(self, cn_name: str) -> MatchResult | None:
        """LLM補完マッチ（Ollama使用、オプション）"""
        if not self.use_llm or not HAS_REQUESTS:
            return None

        try:
            prompt = f"""You are a shoe parts terminology translator.
Given a Chinese shoe part name, return the most likely English equivalent from this list:
{json.dumps(self.en_names, indent=2)}

Chinese part name: {cn_name}

Return ONLY the English name from the list, nothing else.
If no match is found, return "UNKNOWN".
"""
            response = requests.post(
                self.llm_url,
                json={
                    "model": self.llm_model,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                en_name = result.get("response", "").strip()

                # 返された英語名が有効かチェック
                if en_name in self.en_to_part:
                    part = self.en_to_part[en_name]
                    return MatchResult(
                        cn_name=cn_name,
                        en_name=en_name,
                        confidence=self.llm_confidence_threshold,
                        match_type="llm",
                        section=part.get("section"),
                        order=part.get("order"),
                        uom=part.get("uom"),
                        row_in_template=part.get("row_in_template")
                    )

        except Exception as e:
            print(f"LLM matching failed for '{cn_name}': {e}")

        return None

    def match(self, cn_name: str) -> MatchResult:
        """
        中国語部品名をマッチングする。

        マッチング順序:
        1. 完全一致
        2. 正規化一致
        3. Fuzzyマッチ
        4. LLM補完（有効な場合）
        5. UNKNOWN

        Returns:
            MatchResult
        """
        # 1. 完全一致
        result = self._match_exact(cn_name)
        if result:
            return result

        # 2. 正規化一致
        result = self._match_normalized(cn_name)
        if result:
            return result

        # 3. Fuzzyマッチ
        result = self._match_fuzzy(cn_name)
        if result:
            return result

        # 4. LLM補完（オプション）
        if self.use_llm:
            result = self._match_llm(cn_name)
            if result:
                return result

        # 5. UNKNOWN
        return MatchResult(
            cn_name=cn_name,
            en_name=f"UNKNOWN: {cn_name}",
            confidence=0.0,
            match_type="unknown"
        )

    def match_all(self, cn_names: list[str]) -> dict[str, MatchResult]:
        """
        複数の中国語部品名をマッチングする。

        Returns:
            {cn_name: MatchResult}
        """
        results = {}
        for cn_name in cn_names:
            results[cn_name] = self.match(cn_name)
        return results


def load_mappings(output_dir: str | Path = None, config_dir: str | Path = None) -> tuple[dict, list]:
    """
    保存済みのマッピング辞書を読み込む。

    Args:
        output_dir: outputs/ ディレクトリ（非推奨、後方互換のため残存）
        config_dir: config/ ディレクトリ

    Note:
        ConfigLoader を使用して config/ から読み込む。
        output_dir は後方互換のため引数として残すが、実際には使用されない。
    """
    from config_loader import ConfigLoader

    if config_dir is None:
        config_dir = Path(__file__).parent.parent / "config"

    loader = ConfigLoader(config_dir)
    cn_en_mapping = loader.load_cn_en_mapping()
    parts_master = loader.load_parts_master()

    return cn_en_mapping, parts_master


def generate_unknown_report(
    results: dict[str, MatchResult],
    source_file: str,
    output_path: str | Path
) -> list[dict]:
    """
    未知部品レポートを生成する。
    """
    from datetime import datetime

    unknown_parts = []

    for cn_name, result in results.items():
        if result.match_type == "unknown" or result.confidence < 0.8:
            unknown_parts.append({
                "cn_name": cn_name,
                "best_match": {
                    "en_name": result.en_name,
                    "confidence": result.confidence,
                    "match_type": result.match_type
                },
                "action_taken": "marked_as_unknown" if result.match_type == "unknown" else "low_confidence"
            })

    report = {
        "generated_at": datetime.now().isoformat(),
        "source_file": str(source_file),
        "total_parts": len(results),
        "unknown_count": len(unknown_parts),
        "unknown_parts": unknown_parts
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    return unknown_parts


def main():
    """テスト実行"""
    import sys

    base_dir = Path(__file__).parent.parent
    output_dir = base_dir / "outputs"
    config_dir = base_dir / "config"

    # まず extract_mizuno_master.py を実行して辞書を生成
    from extract_mizuno_master import extract_parts_master, save_parts_master

    mizuno_file = base_dir / "data" / "muzuno_format修正.xlsx"
    if mizuno_file.exists():
        master = extract_parts_master(mizuno_file)
        save_parts_master(master, output_dir)

    # マッピング読み込み（config/ を優先）
    cn_en_mapping, parts_master = load_mappings(output_dir, config_dir)

    # マッチャー作成（LLMはデフォルトOFF）
    use_llm = "--use-llm" in sys.argv
    matcher = PartsMatcher(
        cn_en_mapping=cn_en_mapping,
        parts_master=parts_master,
        fuzzy_threshold=80.0,
        use_llm=use_llm,
        llm_confidence_threshold=0.7
    )

    print(f"LLM補完: {'ON' if use_llm else 'OFF'}")
    print(f"Fuzzy閾値: {matcher.fuzzy_threshold}%")

    # テストケース
    test_names = [
        "鞋頭",      # 完全一致
        "鞋頭 ",     # 正規化一致
        "鞋头",      # Fuzzy（簡体字）
        "挡泥片外",  # 完全一致
        "未知部品X", # UNKNOWN
    ]

    print("\n=== マッチングテスト ===")
    for cn_name in test_names:
        result = matcher.match(cn_name)
        print(f"'{cn_name}' -> '{result.en_name}' "
              f"(confidence: {result.confidence:.2f}, type: {result.match_type})")


if __name__ == "__main__":
    main()
