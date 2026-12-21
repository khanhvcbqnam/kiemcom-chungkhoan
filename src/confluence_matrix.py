"""
Module src/confluence_matrix.py:
Tổng Hợp Hội Tụ Đa Bộ Lọc (Confluence Matrix) cho Bước 2 - Tầm Soát Dẫn Sóng.
Hợp nhất kết quả từ 5 bộ lọc (DK, VSA, TD, NN, MA) và/hoặc file CSV tải lên,
chấm điểm hội tụ và gắn nhãn cảnh báo loại trừ (Veto Flags).
"""

import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

SOURCE_ORDER = ["DK", "VSA", "TD", "NN", "MA"]

SOURCE_LABELS = {
    "DK": "Đề Kháng & Radar T+5",
    "VSA": "Quét Tín Hiệu VSA - VCP",
    "TD": "Tạo Đáy Trước VN-Index",
    "NN": "NN Mua Ròng & CVD Tuần",
    "MA": "Trên MA100 & MA200",
}

SYMBOL_COL_CANDIDATES = ["Mã CK", "Mã CP", "symbol", "Symbol", "SYMBOL", "Ticker", "Mã"]

FIELD_CANDIDATES: Dict[str, List[str]] = {
    "Giá": ["Giá", "Giá Hiện Tại", "Giá Đóng Cửa", "Giá hiện tại", "Close", "close"],
    "% Ngày": ["% Ngày", "% Thay Đổi", "% Biến Động Nhịp", "% Phiên", "pct_change"],
    "GTGD 20P (Tỷ)": ["GTGD 20P (Tỷ)", "GTGD TB 20P (Tỷ)", "GTGD TB (Tỷ)", "GTGD (Tỷ)", "gtgd_20p"],
    "Vol Ratio": ["Vol Ratio", "Vol Ratio (D1)", "Tỷ Lệ Vol", "Vol/MA20", "vol_ratio"],
    "Mansfield RS": ["Mansfield RS", "RS", "mansfield_rs"],
    "Cách 52W (%)": ["Cách 52W (%)", "% Cách Đỉnh 52W", "Cách Đỉnh 52W (%)", "Cách Đáy 52W (%)", "dist_52w"],
    "Điểm HT": ["Điểm HT", "Điểm Hội Tụ", "Điểm Tổng Hợp", "Điểm Đề Kháng", "Điểm", "score", "confluence_score"],
    "Tín hiệu VSA": ["Tín hiệu VSA", "Tín Hiệu VSA", "Tín Hiệu VSA (1-3P)", "Tín Hiệu VSA Gần Nhất", "VSA"],
    "Phân Kỳ CVD": ["Phân Kỳ CVD", "Cảnh Báo CVD", "CVD", "cvd_divergence"],
    "Cấu Trúc MA": ["Cấu Trúc MA", "Cấu Trúc Xu Hướng MA", "Vị Thế MA", "Trạng Thái MA"],
    "Đáy trước (P)": ["Đáy trước (P)", "Tạo đáy trước (Phiên)", "Số phiên tạo đáy trước"],
}

NUMERIC_FIELDS = {"Giá", "% Ngày", "GTGD 20P (Tỷ)", "Vol Ratio", "Mansfield RS", "Cách 52W (%)", "Điểm HT", "Đáy trước (P)"}
VETO_VSA_KEYWORDS = ("ut", "upthrust", "evr-d", "no demand", "buying climax")


def parse_float(val: Any) -> Optional[float]:
    """Chuyển đổi giá trị bất kỳ (kể cả chuỗi có %, x, dấu phẩy) sang float an toàn."""
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    if isinstance(val, (int, float, np.number)):
        return float(val)
    s = str(val).strip()
    if not s or s in ("—", "-", "N/A", "nan", "None", "null"):
        return None
    s = s.replace(",", "").replace("%", "").replace("x", "").replace("X", "").strip()
    m = re.search(r"[-+]?\d*\.?\d+", s)
    if not m:
        return None
    try:
        return float(m.group(0))
    except (ValueError, TypeError):
        return None


def detect_symbol_col(df: pd.DataFrame) -> Optional[str]:
    """Tự động nhận diện cột mã cổ phiếu trong DataFrame."""
    if df is None or df.empty:
        return None
    cols_lower = {str(c).strip().lower(): c for c in df.columns}
    for cand in SYMBOL_COL_CANDIDATES:
        if cand in df.columns:
            return cand
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    return None


def infer_source_from_filename(filename: str) -> str:
    """Suy đoán mã nguồn bộ lọc (DK/VSA/TD/NN/MA) từ tên file CSV."""
    name = str(filename).lower()
    if any(k in name for k in ("resilient", "de_khang", "dekhang", "radar", "_dk")):
        return "DK"
    if any(k in name for k in ("vsa", "vcp", "screener")):
        return "VSA"
    if any(k in name for k in ("early", "tao_day", "taoday", "bottom", "_td")):
        return "TD"
    if any(k in name for k in ("weekly", "flow", "khoi_ngoai", "khoingoai", "_nn")):
        return "NN"
    if any(k in name for k in ("ma100", "ma200", "_ma")):
        return "MA"
    stem = re.sub(r"[^a-zA-Z0-9]+", "_", str(filename).rsplit(".", 1)[0]).strip("_").upper()
    return stem[:12] or "CSV"


def _extract_row_field(row: pd.Series, col_lookup: Dict[str, str], field_name: str) -> Any:
    """Trích xuất giá trị trường ưu tiên từ một dòng DataFrame."""
    for cand in FIELD_CANDIDATES.get(field_name, []):
        actual_col = col_lookup.get(cand.lower())
        if actual_col is not None:
            v = row.get(actual_col)
            if v is not None and not (isinstance(v, float) and np.isnan(v)):
                s = str(v).strip()
                if s and s not in ("—", "nan", "None"):
                    return v
    return None


def _compute_veto_flags(record: Dict[str, Any]) -> str:
    """Gắn nhãn cảnh báo loại trừ (Veto Flags) cho từng mã."""
    flags: List[str] = []

    pct_day = record.get("% Ngày")
    if pct_day is not None and pct_day <= -3.0:
        flags.append("Xả")

    cvd_str = str(record.get("Phân Kỳ CVD") or "").lower()
    if "phân kỳ âm" in cvd_str or "phan ky am" in cvd_str:
        flags.append("Phân kỳ Âm CVD")

    vsa_str = str(record.get("Tín hiệu VSA") or "").lower()
    if any(kw in vsa_str for kw in VETO_VSA_KEYWORDS):
        flags.append("Nến cảnh báo")

    gtgd = record.get("GTGD 20P (Tỷ)")
    if gtgd is not None and gtgd < 3.0:
        flags.append("Thanh khoản mỏng")

    price = record.get("Giá")
    if price is not None and price < 5.0:
        flags.append("Penny")

    return ", ".join(flags) if flags else "Đạt chuẩn"


def build_confluence_matrix(sources_dict: Dict[str, Optional[pd.DataFrame]]) -> pd.DataFrame:
    """
    Gộp kết quả từ nhiều bộ lọc Bước 2 theo mã duy nhất, chấm điểm hội tụ
    và gắn nhãn Veto Flags.
    """
    active_sources: List[Tuple[str, pd.DataFrame]] = []
    ordered_keys = [k for k in SOURCE_ORDER if k in sources_dict] + [
        k for k in sources_dict.keys() if k not in SOURCE_ORDER
    ]
    for key in ordered_keys:
        df = sources_dict.get(key)
        if df is not None and isinstance(df, pd.DataFrame) and not df.empty:
            if detect_symbol_col(df) is not None:
                active_sources.append((key, df))

    total_sources = len(active_sources)
    if total_sources == 0:
        return pd.DataFrame()

    merged: Dict[str, Dict[str, Any]] = {}

    for src_name, df in active_sources:
        sym_col = detect_symbol_col(df)
        if sym_col is None:
            continue
        col_lookup = {str(c).strip().lower(): c for c in df.columns}

        for _, row in df.iterrows():
            raw_sym = row.get(sym_col)
            if raw_sym is None or (isinstance(raw_sym, float) and np.isnan(raw_sym)):
                continue
            sym = str(raw_sym).strip().upper()
            if not sym or sym in ("NAN", "NONE"):
                continue

            if sym not in merged:
                merged[sym] = {
                    "Mã CK": sym,
                    "_sources": [],
                }
                for f in FIELD_CANDIDATES:
                    merged[sym][f] = None

            rec = merged[sym]
            if src_name not in rec["_sources"]:
                rec["_sources"].append(src_name)

            for field_name in FIELD_CANDIDATES:
                val = _extract_row_field(row, col_lookup, field_name)
                if val is None:
                    continue
                if field_name in NUMERIC_FIELDS:
                    num = parse_float(val)
                    if num is None:
                        continue
                    if rec[field_name] is None:
                        rec[field_name] = num
                    elif field_name == "Điểm HT":
                        rec[field_name] = max(rec[field_name], num)
                else:
                    s_val = str(val).strip()
                    if rec[field_name] is None:
                        rec[field_name] = s_val
                    elif field_name == "Tín hiệu VSA" and s_val not in rec[field_name]:
                        rec[field_name] = f"{rec[field_name]} | {s_val}"

    rows: List[Dict[str, Any]] = []
    for sym, rec in merged.items():
        matched = rec.pop("_sources")
        cnt = len(matched)
        rec["Hội tụ"] = cnt
        rec["Tỷ lệ"] = f"{cnt}/{total_sources}"
        rec["Nguồn khớp"] = " + ".join(matched)
        rec["Cảnh báo"] = _compute_veto_flags(rec)
        rows.append(rec)

    out_df = pd.DataFrame(rows)
    if out_df.empty:
        return out_df

    out_df["_sort_ht"] = pd.to_numeric(out_df["Điểm HT"], errors="coerce").fillna(-1e9)
    out_df["_sort_rs"] = pd.to_numeric(out_df["Mansfield RS"], errors="coerce").fillna(-1e9)
    out_df = out_df.sort_values(
        by=["Hội tụ", "_sort_ht", "_sort_rs", "Mã CK"],
        ascending=[False, False, False, True],
    ).drop(columns=["_sort_ht", "_sort_rs"]).reset_index(drop=True)

    ordered_cols = [
        "Mã CK",
        "Hội tụ",
        "Tỷ lệ",
        "Nguồn khớp",
        "Cảnh báo",
        "Giá",
        "% Ngày",
        "GTGD 20P (Tỷ)",
        "Vol Ratio",
        "Mansfield RS",
        "Cách 52W (%)",
        "Điểm HT",
        "Tín hiệu VSA",
        "Phân Kỳ CVD",
        "Cấu Trúc MA",
        "Đáy trước (P)",
    ]
    existing_ordered = [c for c in ordered_cols if c in out_df.columns]
    return out_df[existing_ordered]


def filter_confluence_matrix(
    df: pd.DataFrame,
    min_matches: int = 2,
    min_price: float = 5.0,
    min_gtgd: float = 3.0,
    hide_warnings: bool = True,
) -> pd.DataFrame:
    """Lọc bảng tổng hợp hội tụ theo 4 bộ lọc loại trừ trên giao diện."""
    if df is None or df.empty:
        return pd.DataFrame()

    mask = df["Hội tụ"].fillna(0).astype(int) >= int(min_matches)

    if min_price > 0 and "Giá" in df.columns:
        price_num = pd.to_numeric(df["Giá"], errors="coerce")
        mask &= price_num.isna() | (price_num >= float(min_price))

    if min_gtgd > 0 and "GTGD 20P (Tỷ)" in df.columns:
        gtgd_num = pd.to_numeric(df["GTGD 20P (Tỷ)"], errors="coerce")
        mask &= gtgd_num.isna() | (gtgd_num >= float(min_gtgd))

    if hide_warnings and "Cảnh báo" in df.columns:
        mask &= df["Cảnh báo"].astype(str) == "Đạt chuẩn"

    return df.loc[mask].reset_index(drop=True)
