import datetime as dt
import io
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from config import (
    DATA_DIR,
    DEFAULT_BENCHMARK,
    IS_LOCAL_DATA,
    VSA_SIGNAL_CONFIG,
    get_gdrive_eod_file_id,
)
from src.cloud_sync import ensure_cloud_eod
from src.backtest_engine import (
    aggregate_backtest_metrics,
    backtest_single_symbol,
    run_portfolio_backtest,
)
from src.candle_reader import analyze_single_candle, get_recent_candles_table
from src.ai_narrator import render_ai_wyckoff_assistant_widget
from src.knowledge_base import AutoPlaybookAuditor, render_playbook_status_widget
from src.data_loader import (
    load_stock_data,
    resample_weekly,
    scan_available_symbols,
)
from src.early_bottom_scanner import DATA_DIR
from src.resilient_scanner import (
    ResilientMarketScanner,
    add_to_resilient_watchlist,
    audit_radar_records,
    clean_violated_radar_records,
    get_resilient_watchlist,
    recalibrate_radar_anchor_prices,
    remove_from_resilient_watchlist,
    sanitize_radar_records_mode,
    update_and_audit_resilient_watchlist,
)
from src.market_regime import analyze_market_regime
from src.orderflow import analyze_orderflow, get_latest_orderflow_summary
from src.portfolio_tracker import (
    add_position,
    close_position,
    delete_position,
    get_all_positions,
    get_open_positions,
    update_portfolio_pnl,
)
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data
import importlib
import src.risk_manager
try:
    importlib.reload(src.risk_manager)
except Exception:
    pass
from src.risk_manager import calculate_position_size, suggest_sl_from_vsa, generate_defensive_plan
import src.screener
try:
    importlib.reload(src.screener)
except Exception:
    pass
from src.screener import (
    run_early_reversal_screener,
    run_ma100_ma200_screener,
    run_market_screener,
    run_weekly_foreign_and_demand_screener,
)
from src.sector_rotation import (
    SECTOR_MAPPING,
    calculate_sector_breadth_and_rs,
    get_all_sectors,
    get_sector_top_stocks,
    get_top_leaders_across_leading_sectors,
)
from src.signal_generator import (
    generate_stock_recommendation,
    generate_next_session_triggers,
)
from src.vsa_engine import analyze_vsa, detect_sos_lps_sequence, detect_vcp_multi_stage
from src.watchlist_manager import add_to_watchlist, get_watchlist, remove_from_watchlist
from src.batch_exporter import parse_symbol_list, run_batch_multi_agent_export
from src.daily_autopilot import run_daily_autopilot
from src.confluence_matrix import (
    SOURCE_LABELS,
    build_confluence_matrix,
    filter_confluence_matrix,
    infer_source_from_filename,
)

# ==============================================================================
# CẤU HÌNH TRANG STREAMLIT & CSS GIAO DIỆN CHUYÊN NGHIỆP (DARK FINTECH THEME)
# ==============================================================================
st.set_page_config(
    page_title="VSA - VCP - Mansfield RS - Orderflow Pro Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
        .stApp {
            background-color: #0B0E14;
            color: #E2E8F0;
        }
        /* =====================================================================
           TỐI ƯU HÓA ĐỘ TƯƠNG PHẢN & CHỮ MENU SIDEBAR SẮC NÉT (HIGH CONTRAST)
           ===================================================================== */
        section[data-testid="stSidebar"] {
            background-color: #0E131F !important;
            border-right: 1px solid #1E293B !important;
            color: #F8FAFC !important;
        }
        section[data-testid="stSidebar"] h1,
        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3 {
            color: #38BDF8 !important;
            font-weight: 700 !important;
            letter-spacing: 0.02em !important;
        }
        /* Nhãn tiêu đề input & widget trong Sidebar */
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] label p,
        section[data-testid="stSidebar"] .stWidgetLabel {
            color: #F8FAFC !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
            line-height: 1.4 !important;
        }
        section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #E2E8F0 !important;
            font-size: 0.92rem !important;
        }
        /* Định dạng Menu Radio (Chế độ vận hành) rõ nét từng dòng */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] > label {
            color: #38BDF8 !important;
            font-size: 1.05rem !important;
            font-weight: 700 !important;
            margin-bottom: 8px !important;
            display: flex !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] {
            background: rgba(26, 34, 52, 0.85) !important;
            border: 1px solid rgba(59, 75, 104, 0.8) !important;
            border-radius: 8px !important;
            padding: 8px 12px !important;
            margin-bottom: 6px !important;
            transition: all 0.2s ease-in-out !important;
            cursor: pointer !important;
            display: flex !important;
            align-items: center !important;
            box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2) !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label:hover,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"]:hover {
            background: rgba(14, 165, 233, 0.22) !important;
            border-color: #38BDF8 !important;
            transform: translateX(4px) !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label p,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label span,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] p,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] span,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"] div {
            color: #FFFFFF !important;
            font-size: 0.95rem !important;
            font-weight: 600 !important;
            letter-spacing: 0.01em !important;
            opacity: 1 !important;
        }
        /* Khi Radio Option được chọn (Checked) */
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked),
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) {
            background: linear-gradient(90deg, rgba(14, 165, 233, 0.38) 0%, rgba(30, 41, 59, 0.90) 100%) !important;
            border: 1.5px solid #00E5FF !important;
            box-shadow: 0 0 12px rgba(0, 229, 255, 0.35) !important;
        }
        section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] > label:has(input:checked) p,
        section[data-testid="stSidebar"] div[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked) p {
            color: #00E5FF !important;
            font-weight: 700 !important;
        }
        /* Dòng chú thích / Caption dưới nút bấm & input */
        section[data-testid="stSidebar"] .stCaption,
        section[data-testid="stSidebar"] small,
        section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            color: #CBD5E1 !important;
            font-size: 0.86rem !important;
            font-weight: 500 !important;
            line-height: 1.35 !important;
        }
        /* Khung nhập liệu (Input & Selectbox) trên Sidebar */
        section[data-testid="stSidebar"] div[data-baseweb="input"],
        section[data-testid="stSidebar"] div[data-baseweb="base-input"] {
            background-color: #1A2234 !important;
            border-color: #3B4B68 !important;
            border-radius: 8px !important;
        }
        section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
            background-color: #1A2234 !important;
            border-color: #3B4B68 !important;
            color: #FFFFFF !important;
            border-radius: 8px !important;
        }
        section[data-testid="stSidebar"] div[data-baseweb="select"] span {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }
        section[data-testid="stSidebar"] input {
            color: #FFFFFF !important;
            background-color: #1A2234 !important;
            border: 1px solid #3B4B68 !important;
            font-weight: 600 !important;
            border-radius: 6px !important;
        }
        section[data-testid="stSidebar"] input:focus {
            border-color: #00E5FF !important;
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.3) !important;
        }
            box-shadow: 0 0 8px rgba(0, 229, 255, 0.3) !important;
        }
        /* Nút bấm trên Sidebar */
        section[data-testid="stSidebar"] .stButton > button {
            background-color: #1A2234 !important;
            color: #FFFFFF !important;
            border: 1px solid #3B4B68 !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            transition: all 0.2s ease !important;
        }
        section[data-testid="stSidebar"] .stButton > button:hover {
            background-color: #0284C7 !important;
            color: #FFFFFF !important;
            border-color: #38BDF8 !important;
            box-shadow: 0 0 10px rgba(56, 189, 248, 0.35) !important;
        }
        .metric-card {
            background: linear-gradient(145deg, #131A2A, #0F1522);
            border: 1px solid #1E293B;
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
            height: 100%;
        }
        .metric-title {
            font-size: 0.78rem;
            color: #94A3B8;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            margin-bottom: 6px;
            font-weight: 600;
        }
        .metric-value {
            font-size: 1.28rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-bottom: 4px;
        }
        .metric-sub {
            font-size: 0.80rem;
            color: #64748B;
        }
        .badge-bull { color: #00E676; font-weight: 600; }
        .badge-bear { color: #FF5252; font-weight: 600; }
        .badge-warn { color: #FFD600; font-weight: 600; }
        .badge-info { color: #00E5FF; font-weight: 600; }
        .header-banner {
            background: linear-gradient(90deg, #111827 0%, #1E293B 100%);
            border-left: 4px solid #00E5FF;
            padding: 12px 18px;
            border-radius: 8px;
            margin-bottom: 14px;
        }
        /* =====================================================================
           RESPONSIVE MOBILE / IPHONE OPTIMIZATION (<= 768px)
           ===================================================================== */
        @media (max-width: 768px) {
            .stApp {
                overflow-x: hidden !important;
            }
            .main .block-container,
            section.main > div.block-container {
                padding: 0.75rem 0.65rem 2.5rem 0.65rem !important;
                max-width: 100% !important;
            }
            div[data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: 0.5rem !important;
            }
            div[data-testid="stHorizontalBlock"] > div[data-testid="column"] {
                min-width: min(100%, 160px) !important;
                flex: 1 1 100% !important;
            }
            .stTabs [data-baseweb="tab-list"] {
                overflow-x: auto !important;
                overflow-y: hidden !important;
                -webkit-overflow-scrolling: touch !important;
                flex-wrap: nowrap !important;
                gap: 4px !important;
                scrollbar-width: none !important;
            }
            .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar {
                display: none !important;
            }
            .stTabs [data-baseweb="tab"] {
                white-space: nowrap !important;
                flex-shrink: 0 !important;
                padding: 8px 12px !important;
                font-size: 0.85rem !important;
            }
            .metric-card {
                padding: 10px 12px !important;
                margin-bottom: 6px !important;
            }
            .metric-value {
                font-size: 1.05rem !important;
            }
            .header-banner {
                padding: 10px 12px !important;
                font-size: 0.88rem !important;
                word-break: break-word !important;
            }
            .stButton > button {
                min-height: 42px !important;
                font-size: 0.9rem !important;
            }
            input, textarea, select {
                font-size: 16px !important;
            }
            div[data-testid="stDataFrame"],
            div[data-testid="stPlotlyChart"] {
                max-width: 100% !important;
                overflow-x: auto !important;
                -webkit-overflow-scrolling: touch !important;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==============================================================================
# CÁC HÀM CACHE TẢI & XỬ LÝ DỮ LIỆU
# ==============================================================================
@st.cache_data(ttl=600, show_spinner=False)
def cached_scan_symbols(data_dir_str: str) -> Dict[str, str]:
    sym_map = scan_available_symbols(Path(data_dir_str), use_cache=False)
    return {k: str(v) for k, v in sym_map.items()}


@st.cache_data(ttl=600, show_spinner=False)
def cached_load_benchmark(data_dir_str: str, benchmark_sym: str) -> Optional[pd.DataFrame]:
    return load_benchmark_data(Path(data_dir_str), preferred_symbol=benchmark_sym)


def _extract_clean_symbols(df: Optional[pd.DataFrame]) -> list:
    """Trích xuất danh sách mã cổ phiếu đã chuẩn hóa (strip().upper()) và khử trùng."""
    if df is None or not isinstance(df, pd.DataFrame) or df.empty:
        return []
    sym_col = None
    for cand in ("Mã CK", "Mã CP", "symbol", "Symbol", "SYMBOL", "Ticker", "Mã"):
        if cand in df.columns:
            sym_col = cand
            break
    if sym_col is None:
        return []
    seen = set()
    out = []
    for raw in df[sym_col].dropna().tolist():
        s = str(raw).strip().upper()
        if s and s not in ("NAN", "NONE") and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _update_leader_pool(pool_key: str, df: Optional[pd.DataFrame]) -> list:
    """Cập nhật một pool cụ thể trong st.session_state['leader_scan_pools']."""
    pools = st.session_state.setdefault("leader_scan_pools", {})
    syms = _extract_clean_symbols(df)
    pools[pool_key] = syms
    return syms


def _sync_leader_scan_pools() -> Dict[str, list]:
    """
    Đồng bộ st.session_state['leader_scan_pools'] từ kết quả các tab Bước 2
    và fallback từ file lưu sẵn (data/resilient_watchlist.json) nếu chưa quét.
    """
    existing = st.session_state.get("leader_scan_pools", {}) or {}
    pools: Dict[str, list] = {
        "resilient_t5": existing.get("resilient_t5", []),
        "vsa_vcp": existing.get("vsa_vcp", []),
        "bottom_first": existing.get("bottom_first", []),
        "foreign_cvd": existing.get("foreign_cvd", []),
        "above_ma100_200": existing.get("above_ma100_200", []),
        "confluence": existing.get("confluence", []),
    }

    mapping = {
        "resilient_t5": "resilient_scan_df",
        "vsa_vcp": "screener_results",
        "bottom_first": "early_reversal_results",
        "foreign_cvd": "weekly_flow_results",
        "above_ma100_200": "ma100_200_results",
        "confluence": "confluence_results_df",
    }
    for p_key, ss_key in mapping.items():
        df_val = st.session_state.get(ss_key)
        if isinstance(df_val, pd.DataFrame) and not df_val.empty:
            pools[p_key] = _extract_clean_symbols(df_val)

    # Fallback cho resilient_t5 từ data/resilient_watchlist.json nếu chưa quét trong phiên
    if not pools["resilient_t5"]:
        try:
            radar_items = get_resilient_watchlist()
            seen_r = set()
            r_syms = []
            for it in radar_items:
                rs = str(it.get("symbol", "")).strip().upper()
                if rs and rs not in seen_r:
                    seen_r.add(rs)
                    r_syms.append(rs)
            pools["resilient_t5"] = r_syms
        except Exception:
            pass

    # Fallback cho confluence: tự gộp nhanh nếu các bảng thành phần đã có
    if not pools["confluence"]:
        try:
            src_map = {
                "DK": st.session_state.get("resilient_scan_df"),
                "VSA": st.session_state.get("screener_results"),
                "TD": st.session_state.get("early_reversal_results"),
                "NN": st.session_state.get("weekly_flow_results"),
                "MA": st.session_state.get("ma100_200_results"),
            }
            if any(isinstance(v, pd.DataFrame) and not v.empty for v in src_map.values()):
                raw_m = build_confluence_matrix(src_map)
                if not raw_m.empty:
                    filt_m = filter_confluence_matrix(raw_m, min_matches=2, min_price=5.0, min_gtgd=3.0, hide_warnings=True)
                    pools["confluence"] = _extract_clean_symbols(filt_m if not filt_m.empty else raw_m)
        except Exception:
            pass

    st.session_state["leader_scan_pools"] = pools
    return pools


@st.cache_data(ttl=300, show_spinner=False)
def load_and_analyze_full(
    symbol: str,
    data_dir_str: str,
    benchmark_sym: str,
    ma_fast: int,
    ma_slow: int,
    as_of_date_str: str = "",
) -> Optional[Dict[str, Any]]:
    data_dir = Path(data_dir_str)
    # Nếu chọn ngày trong quá khứ, đọc nhiều bản ghi hơn (1500 phiên ~ 6 năm) để đảm bảo đủ lịch sử trước ngày đó
    max_bars_to_load = 1500 if as_of_date_str else None
    df = load_stock_data(symbol, data_dir=data_dir, max_bars=max_bars_to_load)
    if df is None or df.empty:
        return None

    bm_df = cached_load_benchmark(data_dir_str, benchmark_sym)

    if as_of_date_str:
        cutoff_ts = pd.to_datetime(as_of_date_str)
        df = df[df["date"] <= cutoff_ts].reset_index(drop=True)
        if df.empty or len(df) < 15:
            return None
        if bm_df is not None and not bm_df.empty:
            bm_df = bm_df[bm_df["date"] <= cutoff_ts].reset_index(drop=True)

    # Xử lý D1 (Khung Ngày)
    d1 = analyze_vsa(df)
    d1[f"ma_{ma_fast}"] = d1["close"].rolling(window=ma_fast, min_periods=3).mean()
    d1[f"ma_{ma_slow}"] = d1["close"].rolling(window=ma_slow, min_periods=5).mean()
    d1 = calculate_mansfield_rs(d1, benchmark_df=bm_df, data_dir=data_dir)
    d1 = analyze_orderflow(d1)
    vcp_d1 = detect_vcp_multi_stage(d1)

    # Xử lý W1 (Khung Tuần)
    w1_raw = resample_weekly(df)
    bm_w1 = resample_weekly(bm_df) if bm_df is not None and not bm_df.empty else None
    w1 = analyze_vsa(w1_raw, lookback=12)
    w1["ma_10w"] = w1["close"].rolling(window=10, min_periods=3).mean()
    w1["ma_30w"] = w1["close"].rolling(window=30, min_periods=5).mean()
    w1 = calculate_mansfield_rs(w1, benchmark_df=bm_w1, sma_period=30, data_dir=data_dir)
    w1 = analyze_orderflow(w1, divergence_window=12)

    return {
        "d1": d1,
        "w1": w1,
        "vcp_d1": vcp_d1,
    }


def classify_wyckoff_weekly_phase(w1_df: pd.DataFrame) -> Dict[str, str]:
    """
    Xác định Pha Wyckoff / Xu hướng chủ đạo trên khung Tuần (W1) dựa vào cấu trúc
    MA10 tuần, MA30 tuần, Mansfield RS và VSA.
    """
    if w1_df is None or len(w1_df) < 10:
        return {
            "phase": "Chưa đủ dữ liệu W1",
            "color": "badge-info",
            "desc": "Cần tối thiểu 10 tuần dữ liệu để xác định pha Wyckoff.",
        }

    last = w1_df.iloc[-1]
    close = float(last["close"])
    ma10 = float(last.get("ma_10w", close))
    ma30 = float(last.get("ma_30w", close))
    ma30_prev = float(w1_df["ma_30w"].iloc[-5]) if len(w1_df) >= 5 and pd.notna(w1_df["ma_30w"].iloc[-5]) else ma30
    ma30_rising = ma30 >= ma30_prev
    rs_w = float(last.get("mansfield_rs", 0.0))

    if close > ma10 and ma10 >= ma30 and ma30_rising:
        return {
            "phase": "Pha E - Đẩy Giá Chủ Đạo (Markup / Stage 2)",
            "color": "badge-bull",
            "desc": f"Giá nằm trên MA10W ({ma10:,.2f}) & MA30W ({ma30:,.2f}) đang dốc lên, RS W1 = {rs_w:+.2f}. Ưu tiên tìm điểm mua VSA/VCP trên D1.",
        }
    if close >= ma30 and not ma30_rising:
        return {
            "phase": "Pha B/C - Tích Lũy Nền Lớn (Accumulation / Re-Accumulation)",
            "color": "badge-info",
            "desc": f"Giá tích lũy trên MA30W ({ma30:,.2f}), hấp thụ nguồn cung. Chờ tín hiệu Test Cung / SOS trên D1 để giải ngân.",
        }
    if close < ma10 and close >= ma30 * 0.96 and ma30_rising:
        return {
            "phase": "Pha Điều Chỉnh Tái Tích Lũy (Pullback / Back-up to Creek)",
            "color": "badge-warn",
            "desc": f"Xu hướng tuần vẫn tăng (MA30W dốc lên tại {ma30:,.2f}) nhưng đang điều chỉnh ngắn hạn dưới MA10W ({ma10:,.2f}).",
        }
    if close < ma30 and ma30_rising:
        return {
            "phase": "Pha Phân Phối / Cảnh Báo Gãy Xu Hướng (Distribution)",
            "color": "badge-warn",
            "desc": f"Giá đánh mất mốc MA30W ({ma30:,.2f}). Cần thận trọng với các nến Upthrust khối lượng lớn.",
        }
    return {
        "phase": "Pha Đè Giá / Tích Lũy Đáy (Markdown / Early Stage 1)",
        "color": "badge-bear",
        "desc": f"Giá dưới MA10W ({ma10:,.2f}) & MA30W ({ma30:,.2f}) đang hướng xuống. Chỉ theo dõi khi có Stopping Volume.",
    }


# ==============================================================================
# XÂY DỰNG BIỂU ĐỒ PLOTLY ĐA TẦNG (4 TẦNG ĐỒNG BỘ TRỤC X)
# ==============================================================================
def build_multi_layer_chart(
    df: pd.DataFrame,
    vcp_info: Dict[str, Any],
    symbol: str,
    ma_fast: int = 20,
    ma_slow: int = 50,
    display_bars: int = 120,
) -> go.Figure:
    plot_df = df.iloc[-display_bars:].copy().reset_index(drop=True)
    dates = plot_df["date"]

    fig = make_subplots(
        rows=4,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.46, 0.18, 0.18, 0.18],
        specs=[
            [{"secondary_y": False}],
            [{"secondary_y": False}],
            [{"secondary_y": False}],
            [{"secondary_y": True}],
        ],
        subplot_titles=(
            f"TẦNG 1: {symbol} - HÀNH ĐỘNG GIÁ (OHLC), MA{ma_fast}/MA{ma_slow}, NHÃN NẾN VSA & KHÁNG CỰ VCP PIVOT",
            "TẦNG 2: KHỐI LƯỢNG GIAO DỊCH & MỐC CẠN CUNG (MA20 / MA50 VOLUME)",
            "TẦNG 3: SỨC MẠNH TƯƠNG ĐỐI MANSFIELD RS (SO VỚI CHỈ SỐ THỊ TRƯỜNG CHUNG)",
            "TẦNG 4: DÒNG TIỀN KHỐI NGOẠI MUA/BÁN RÒNG & ĐƯỜNG TÍCH LŨY CUNG CẦU (CVD)",
        ),
    )

    # --------------------------------------------------------------------------
    # TẦNG 1: NẾN OHLC + ĐƯỜNG MA + ĐƯỜNG PIVOT VCP + NHÃN VSA TRỰC QUAN
    # --------------------------------------------------------------------------
    hover_text_price = [
        f"<b>{symbol}</b> | {pd.to_datetime(r['date']).strftime('%d/%m/%Y')}<br>"
        f"Open: {r['open']:,.2f} | High: {r['high']:,.2f}<br>"
        f"Low: {r['low']:,.2f} | Close: {r['close']:,.2f}<br>"
        f"Spread Ratio: {r['spread_ratio']:.2f}x | Close Pos: {r['close_pos']*100:.0f}%<br>"
        f"Vol Ratio: {r['vol_ratio']:.2f}x | VSA: <b>{r['vsa_signal'] or 'Bình thường'}</b>"
        for _, r in plot_df.iterrows()
    ]

    fig.add_trace(
        go.Candlestick(
            x=dates,
            open=plot_df["open"],
            high=plot_df["high"],
            low=plot_df["low"],
            close=plot_df["close"],
            name="Giá OHLC",
            increasing_line_color="#00E676",
            increasing_fillcolor="#00E676",
            decreasing_line_color="#FF5252",
            decreasing_fillcolor="#FF5252",
            hovertext=hover_text_price,
            hoverinfo="text",
        ),
        row=1,
        col=1,
    )

    if f"ma_{ma_fast}" in plot_df.columns:
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=plot_df[f"ma_{ma_fast}"],
                mode="lines",
                name=f"MA{ma_fast}",
                line=dict(color="#38BDF8", width=1.6),
            ),
            row=1,
            col=1,
        )

    if f"ma_{ma_slow}" in plot_df.columns:
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=plot_df[f"ma_{ma_slow}"],
                mode="lines",
                name=f"MA{ma_slow}",
                line=dict(color="#F59E0B", width=1.8),
            ),
            row=1,
            col=1,
        )

    if "ma100" in plot_df.columns and ma_fast != 100 and ma_slow != 100:
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=plot_df["ma100"],
                mode="lines",
                name="MA100",
                line=dict(color="#10B981", width=1.5, dash="dot"),
            ),
            row=1,
            col=1,
        )

    if "ma200" in plot_df.columns and ma_fast != 200 and ma_slow != 200:
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=plot_df["ma200"],
                mode="lines",
                name="MA200",
                line=dict(color="#A855F7", width=1.8),
            ),
            row=1,
            col=1,
        )

    # Đường kháng cự Pivot VCP và các vòng co hẹp V1, V2, V3
    pivot_price = vcp_info.get("pivot_price", np.nan)
    if pd.notna(pivot_price) and pivot_price > 0:
        fig.add_hline(
            y=pivot_price,
            line_dash="dash",
            line_color="#E040FB",
            line_width=1.8,
            annotation_text=f"  VCP PIVOT: {pivot_price:,.2f} ({vcp_info.get('stage_label', '')})",
            annotation_position="top left",
            annotation_font=dict(color="#E040FB", size=11),
            row=1,
            col=1,
        )

    # Nếu cổ phiếu đang trong cấu trúc SOS -> LPS, vẽ thêm đường Hỗ trợ thân nến SOS trên biểu đồ
    lps_detail = detect_sos_lps_sequence(df, return_details=True)
    if isinstance(lps_detail, dict) and lps_detail.get("is_lps") and pd.notna(lps_detail.get("support_level")):
        sup_lvl = float(lps_detail["support_level"])
        fig.add_hline(
            y=sup_lvl,
            line_dash="dot",
            line_color="#AEEA00",
            line_width=1.6,
            annotation_text=f"  HỖ TRỢ LPS (SAU SOS {lps_detail.get('sos_date', '')}): {sup_lvl:,.2f}",
            annotation_position="bottom left",
            annotation_font=dict(color="#AEEA00", size=10.5),
            row=1,
            col=1,
        )

    contractions = vcp_info.get("contractions", [])
    min_plot_date = pd.to_datetime(dates.min())
    for i, wave in enumerate(contractions, start=1):
        if wave["high_date"] >= min_plot_date:
            fig.add_trace(
                go.Scatter(
                    x=[wave["high_date"], wave["low_date"]],
                    y=[wave["high_price"], wave["low_price"]],
                    mode="lines+markers+text",
                    name=f"VCP V{i} (-{wave['depth_pct']:.1f}%)",
                    line=dict(color="#E040FB", width=2, dash="dot"),
                    marker=dict(size=7, color="#E040FB", symbol="diamond"),
                    text=[f"V{i}", f"-{wave['depth_pct']:.1f}%"],
                    textposition=["top center", "bottom center"],
                    textfont=dict(color="#F3E5F5", size=10),
                    showlegend=True,
                ),
                row=1,
                col=1,
            )

    # Gắn Annotation nhãn VSA trực tiếp lên đầu / chân nến
    price_range = float(plot_df["high"].max() - plot_df["low"].min())
    offset = max(price_range * 0.025, 0.15)
    sig_rows = plot_df[plot_df["vsa_signal"] != ""]

    for _, srow in sig_rows.iterrows():
        sig_name = srow["vsa_signal"]
        cfg = VSA_SIGNAL_CONFIG.get(sig_name)
        if not cfg:
            continue
        is_above = cfg["position"] == "above"
        y_anchor = float(srow["high"]) + offset if is_above else float(srow["low"]) - offset
        ay_val = -22 if is_above else 22
        txt_col = "#FFFFFF" if cfg["short"] in ("EVR-D", "EVR-A", "UT") else "#0B0E14"
        slope_str = f" | Vol Slope 5P: {srow.get('vol_slope_5', 0.0):+.2f}" if "vol_slope_5" in srow else ""

        fig.add_annotation(
            x=srow["date"],
            y=y_anchor,
            text=f"<b>{cfg['short']}</b>",
            hovertext=f"<b>{sig_name}</b><br>{cfg['desc']}<br>Vol Ratio: {srow['vol_ratio']:.2f}x{slope_str}",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.9,
            arrowwidth=1.3,
            arrowcolor=cfg["color"],
            ax=0,
            ay=ay_val,
            font=dict(color=txt_col, size=9.5, family="Arial Black"),
            bgcolor=cfg["color"],
            bordercolor=cfg["color"],
            borderwidth=1,
            borderpad=2,
            row=1,
            col=1,
        )

    # Đánh dấu nến phiên mới nhất trên biểu đồ để trực quan hóa giá đóng cửa hôm nay
    last_row = plot_df.iloc[-1]
    last_dt_str = pd.to_datetime(last_row["date"]).strftime("%d/%m")
    pct_last = ((float(last_row["close"]) - float(plot_df["close"].iloc[-2])) / max(float(plot_df["close"].iloc[-2]), 1e-6) * 100) if len(plot_df) >= 2 else 0.0
    pct_last_sign = "+" if pct_last > 0 else ""
    last_badge_col = "#00E676" if pct_last >= 0 else "#FF5252"
    if not last_row.get("vsa_signal"):
        fig.add_annotation(
            x=last_row["date"],
            y=float(last_row["high"]) + offset,
            text=f"<b>MỚI [{last_dt_str}]: {last_row['close']:,.2f} ({pct_last_sign}{pct_last:.1f}%)</b>",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.8,
            arrowwidth=1.2,
            arrowcolor=last_badge_col,
            ax=0,
            ay=-22,
            font=dict(color="#0B0E14", size=9, family="Arial Black"),
            bgcolor=last_badge_col,
            bordercolor=last_badge_col,
            borderwidth=1,
            borderpad=2,
            row=1,
            col=1,
        )

    # --------------------------------------------------------------------------
    # TẦNG 2: KHỐI LƯỢNG PHÂN MÀU TĂNG/GIẢM + ĐƯỜNG MA20 & MA50 VOL CẠN CUNG
    # --------------------------------------------------------------------------
    vol_colors = np.where(plot_df["close"] >= plot_df["open"], "#00E676", "#FF5252")
    fig.add_trace(
        go.Bar(
            x=dates,
            y=plot_df["volume"],
            name="Khối lượng",
            marker_color=vol_colors,
            opacity=0.85,
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=plot_df["vol_ma20"],
            mode="lines",
            name="Vol MA20",
            line=dict(color="#38BDF8", width=1.4),
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=plot_df["vol_ma50"],
            mode="lines",
            name="Vol MA50 (Mốc VCP)",
            line=dict(color="#FFD600", width=1.6, dash="dot"),
        ),
        row=2,
        col=1,
    )

    # --------------------------------------------------------------------------
    # TẦNG 3: SỨC MẠNH TƯƠNG ĐỐI MANSFIELD RS (TÔ XANH KHI > 0, ĐỎ KHI < 0)
    # --------------------------------------------------------------------------
    rs_vals = plot_df["mansfield_rs"].fillna(0.0)
    rs_pos = np.where(rs_vals >= 0, rs_vals, 0.0)
    rs_neg = np.where(rs_vals < 0, rs_vals, 0.0)

    fig.add_hline(y=0.0, line_color="#94A3B8", line_width=1.2, line_dash="dash", row=3, col=1)

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=rs_pos,
            mode="lines",
            name="Mansfield RS (> 0: Mạnh hơn TT)",
            line=dict(color="#00E676", width=0.5),
            fill="tozeroy",
            fillcolor="rgba(0, 230, 118, 0.28)",
            hoverinfo="skip",
        ),
        row=3,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=rs_neg,
            mode="lines",
            name="Mansfield RS (< 0: Yếu hơn TT)",
            line=dict(color="#FF5252", width=0.5),
            fill="tozeroy",
            fillcolor="rgba(255, 82, 82, 0.25)",
            hoverinfo="skip",
        ),
        row=3,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=rs_vals,
            mode="lines",
            name="Đường Mansfield RS",
            line=dict(color="#E2E8F0", width=1.8),
        ),
        row=3,
        col=1,
    )

    # --------------------------------------------------------------------------
    # TẦNG 4: CỘT MUA/BÁN RÒNG KHỐI NGOẠI + ĐƯỜNG TÍCH LŨY CVD CUNG CẦU
    # --------------------------------------------------------------------------
    fn_vals = plot_df["foreign_net"].fillna(0.0)
    fn_colors = np.where(fn_vals >= 0, "#29B6F6", "#FF7043")

    fig.add_trace(
        go.Bar(
            x=dates,
            y=fn_vals,
            name="NN Mua/Bán Ròng (CP)",
            marker_color=fn_colors,
            opacity=0.78,
        ),
        row=4,
        col=1,
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=plot_df["cvd"],
            mode="lines",
            name="Lũy kế CVD (Dư Mua - Dư Bán)",
            line=dict(color="#FFD600", width=2.1),
        ),
        row=4,
        col=1,
        secondary_y=True,
    )

    # Đánh dấu các điểm Phân kỳ Dương CVD trên tầng 4
    bull_div_rows = plot_df[plot_df["cvd_bullish_div"]]
    if not bull_div_rows.empty:
        fig.add_trace(
            go.Scatter(
                x=bull_div_rows["date"],
                y=bull_div_rows["cvd"],
                mode="markers",
                name="Phân kỳ Dương CVD",
                marker=dict(color="#00E676", size=8, symbol="triangle-up"),
            ),
            row=4,
            col=1,
            secondary_y=True,
        )

    # Cấu hình Layout Dark Theme chuyên nghiệp
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B0E14",
        plot_bgcolor="#0F1522",
        height=920,
        margin=dict(l=45, r=45, t=45, b=30),
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=10.5),
            bgcolor="rgba(15, 21, 34, 0.7)",
        ),
    )

    # Ẩn khoảng trống ngày cuối tuần để trục thời gian mượt mà
    for r in range(1, 5):
        fig.update_xaxes(
            rangebreaks=[dict(bounds=["sat", "mon"])],
            gridcolor="#1E293B",
            showgrid=True,
            row=r,
            col=1,
        )
        fig.update_yaxes(gridcolor="#1E293B", showgrid=True, row=r, col=1)

    fig.update_yaxes(title_text="Giá", row=1, col=1)
    fig.update_yaxes(title_text="Volume", row=2, col=1)
    fig.update_yaxes(title_text="Mansfield RS", row=3, col=1)
    fig.update_yaxes(title_text="NN Ròng", row=4, col=1, secondary_y=False)
    fig.update_yaxes(title_text="CVD Lũy Kế", showgrid=False, row=4, col=1, secondary_y=True)

    return fig


def build_compact_timeframe_chart(
    df: pd.DataFrame,
    title: str,
    ma1_col: str,
    ma1_label: str,
    ma2_col: str,
    ma2_label: str,
    bars: int = 80,
    is_weekly: bool = False,
    pivot_price: float = np.nan,
) -> go.Figure:
    """Biểu đồ 2 tầng (Giá & VSA + Khối lượng & RS) dùng cho Tab 2 Đa Khung Thời Gian W1 vs D1."""
    sub = df.iloc[-bars:].copy().reset_index(drop=True)
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.56, 0.22, 0.22],
        subplot_titles=(title, "Khối lượng & MA20 Vol", "Mansfield RS"),
    )

    fig.add_trace(
        go.Candlestick(
            x=sub["date"],
            open=sub["open"],
            high=sub["high"],
            low=sub["low"],
            close=sub["close"],
            name="OHLC",
            increasing_line_color="#00E676",
            increasing_fillcolor="#00E676",
            decreasing_line_color="#FF5252",
            decreasing_fillcolor="#FF5252",
        ),
        row=1,
        col=1,
    )

    if ma1_col in sub.columns:
        fig.add_trace(
            go.Scatter(
                x=sub["date"],
                y=sub[ma1_col],
                mode="lines",
                name=ma1_label,
                line=dict(color="#38BDF8", width=1.6),
            ),
            row=1,
            col=1,
        )
    if ma2_col in sub.columns:
        fig.add_trace(
            go.Scatter(
                x=sub["date"],
                y=sub[ma2_col],
                mode="lines",
                name=ma2_label,
                line=dict(color="#F59E0B", width=1.8),
            ),
            row=1,
            col=1,
        )

    if pd.notna(pivot_price) and pivot_price > 0:
        fig.add_hline(
            y=pivot_price,
            line_dash="dash",
            line_color="#E040FB",
            annotation_text=f"Pivot: {pivot_price:,.2f}",
            row=1,
            col=1,
        )

    # Nhãn VSA trên biểu đồ
    sig_rows = sub[sub["vsa_signal"] != ""]
    p_range = float(sub["high"].max() - sub["low"].min())
    offset = max(p_range * 0.03, 0.15)
    for _, srow in sig_rows.iterrows():
        cfg = VSA_SIGNAL_CONFIG.get(srow["vsa_signal"])
        if not cfg:
            continue
        is_above = cfg["position"] == "above"
        txt_col = "#FFFFFF" if cfg["short"] in ("EVR-D", "EVR-A", "UT") else "#0B0E14"
        fig.add_annotation(
            x=srow["date"],
            y=float(srow["high"]) + offset if is_above else float(srow["low"]) - offset,
            text=f"<b>{cfg['short']}</b>",
            showarrow=False,
            font=dict(color=txt_col, size=9),
            bgcolor=cfg["color"],
            borderpad=2,
            row=1,
            col=1,
        )

    vol_colors = np.where(sub["close"] >= sub["open"], "#00E676", "#FF5252")
    fig.add_trace(
        go.Bar(x=sub["date"], y=sub["volume"], name="Volume", marker_color=vol_colors),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=sub["date"],
            y=sub["vol_ma20"],
            mode="lines",
            name="Vol MA",
            line=dict(color="#38BDF8", width=1.4),
        ),
        row=2,
        col=1,
    )

    fig.add_hline(y=0.0, line_dash="dash", line_color="#94A3B8", row=3, col=1)
    fig.add_trace(
        go.Scatter(
            x=sub["date"],
            y=sub["mansfield_rs"],
            mode="lines",
            name="Mansfield RS",
            line=dict(color="#00E5FF", width=1.7),
            fill="tozeroy",
            fillcolor="rgba(0, 229, 255, 0.15)",
        ),
        row=3,
        col=1,
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0B0E14",
        plot_bgcolor="#0F1522",
        height=650,
        margin=dict(l=35, r=25, t=40, b=25),
        xaxis_rangeslider_visible=False,
        showlegend=True,
        legend=dict(orientation="h", y=1.03, x=0, font=dict(size=10)),
    )
    if not is_weekly:
        for r in range(1, 4):
            fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])], row=r, col=1)

    return fig


# ==============================================================================
# HÀM HIỂN THỊ ĐỒNG HỒ METRIC TỔNG HỢP PHIÊN GẦN NHẤT
# ==============================================================================
def render_metric_dashboard(df_d1: pd.DataFrame, vcp_info: Dict[str, Any], symbol: str) -> None:
    last = df_d1.iloc[-1]
    prev = df_d1.iloc[-2] if len(df_d1) >= 2 else last
    pct_chg = ((float(last["close"]) - float(prev["close"])) / max(float(prev["close"]), 1e-6)) * 100.0
    last_date_str = pd.to_datetime(last["date"]).strftime("%d/%m")

    # Xác định trạng thái của chính phiên giao dịch mới nhất (last)
    vsa_today = str(last.get("vsa_signal", "")).strip()
    vsa_type_today = str(last.get("vsa_type", "none"))
    vol_slope_5 = float(last.get("vol_slope_5", 0.0))

    if vsa_today:
        vsa_label_today = vsa_today
        vsa_badge_cls = "badge-bull" if vsa_type_today == "bullish" else ("badge-warn" if "No Demand" in vsa_today else "badge-bear")
    else:
        # Nếu phiên mới nhất không có nhãn VSA đặc biệt, hiển thị đúng hành động giá của phiên hôm nay
        if pct_chg >= 2.0 and last["vol_ratio"] >= 1.3:
            vsa_label_today = "Bùng Nổ Tăng Giá (Cầu chủ động)"
            vsa_badge_cls = "badge-bull"
        elif pct_chg > 0:
            vsa_label_today = "Nến Tăng Tiếp Diễn"
            vsa_badge_cls = "badge-bull"
        elif pct_chg <= -2.0 and last["vol_ratio"] >= 1.3:
            vsa_label_today = "Nến Giảm Mạnh (Cung xả)"
            vsa_badge_cls = "badge-bear"
        elif pct_chg < 0:
            vsa_label_today = "Nến Điều Chỉnh Thường"
            vsa_badge_cls = "badge-warn"
        else:
            vsa_label_today = "Nến Giằng Co Giữ Nền"
            vsa_badge_cls = "badge-info"

    # Tìm tín hiệu VSA trước đó trong 3 phiên gần nhất để người dùng nắm bối cảnh
    prior_sig_info = ""
    if len(df_d1) >= 2:
        prior_bars = df_d1.iloc[-4:-1]
        has_prior = prior_bars[prior_bars["vsa_signal"] != ""]
        if not has_prior.empty:
            p_sig = has_prior.iloc[-1]
            p_date_str = pd.to_datetime(p_sig["date"]).strftime("%d/%m")
            p_close = float(p_sig["close"])
            prior_sig_info = f"💡 Tín hiệu VSA trước: <b>{p_sig['vsa_signal']}</b> ({p_date_str} tại giá {p_close:,.2f})"

    recent_vsa_desc = (
        f"Spread: {last['spread_ratio']:.2f}x | Vol: {last['vol_ratio']:.2f}x MA20 | "
        f"Vol Slope: {vol_slope_5:+.2f}"
    )

    rs_val = float(last.get("mansfield_rs", 0.0))
    rs_status = str(last.get("rs_status", "N/A"))
    of_summary = get_latest_orderflow_summary(df_d1)

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        price_badge = "badge-bull" if pct_chg >= 0 else "badge-bear"
        prior_sub_html = f'<div class="metric-sub" style="color:#38BDF8; font-size:0.76rem; margin-top:2px;">{prior_sig_info}</div>' if prior_sig_info else ''
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">1. GIÁ & TRẠNG THÁI ({symbol} - Phiên {last_date_str})</div>
                <div class="metric-value">{last['close']:,.2f} <span class="{price_badge}" style="font-size:0.95rem;">({pct_chg:+.2f}%)</span></div>
                <div class="metric-sub">Hành động giá: <span class="{vsa_badge_cls}">{vsa_label_today}</span></div>
                <div class="metric-sub">{recent_vsa_desc}</div>
                {prior_sub_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        vcp_badge = "badge-bull" if vcp_info["is_vcp"] else ("badge-warn" if vcp_info["is_tightening"] else "badge-info")
        pivot_str = f"{vcp_info['pivot_price']:,.2f}" if pd.notna(vcp_info["pivot_price"]) else "N/A"
        f_slope = vcp_info.get("final_vol_slope", np.nan)
        slope_txt = f" | Slope: <b>{f_slope:+.2f}</b>" if pd.notna(f_slope) else ""
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">2. ĐỘ CO HẸP VCP & PIVOT</div>
                <div class="metric-value"><span class="{vcp_badge}">{vcp_info['status']}</span></div>
                <div class="metric-sub">Biên độ: <b>{vcp_info['depths_str']}</b> | Pivot: <b>{pivot_str}</b></div>
                <div class="metric-sub">Vol cuối / MA50: <b>{vcp_info['final_vol_ratio']}x</b>{slope_txt}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c3:
        rs_badge = "badge-bull" if rs_val > 0 else "badge-bear"
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">3. XẾP HẠNG SỨC MẠNH MANSFIELD RS</div>
                <div class="metric-value"><span class="{rs_badge}">{rs_val:+.2f}</span> — {rs_status}</div>
                <div class="metric-sub">Độ dốc 5 phiên: <b>{last.get('rs_slope', 0.0):+.2f}</b></div>
                <div class="metric-sub">So với chỉ số thị trường chung ({DEFAULT_BENCHMARK})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c4:
        ratio_val = of_summary["bid_ask_ratio"]
        of_badge = "badge-bull" if ratio_val >= 1.0 else "badge-bear"
        fn_val = of_summary["foreign_net"]
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">4. TƯƠNG QUAN DƯ MUA / DƯ BÁN & CVD</div>
                <div class="metric-value"><span class="{of_badge}">{ratio_val:.2f}x</span> (ΔV: {of_summary['volume_delta']:+,.0f})</div>
                <div class="metric-sub">CVD: <b>{of_summary['cvd_divergence']}</b></div>
                <div class="metric-sub">NN Ròng: <b>{fn_val:+,.0f} CP</b> (Lũy kế: {of_summary['foreign_net_cum']:+,.0f})</div>
            </div>
            """,
            unsafe_allow_html=True,
        )



def render_market_regime_banner(data_dir: Path, as_of_date: Optional[str] = None) -> Dict[str, Any]:
    """
    Hiển thị Banner Dashboard Đèn Giao Thông Toàn Thị Trường (Market Regime Traffic Light)
    trên cùng của ứng dụng (trên cả hệ thống Tab).
    """
    regime = analyze_market_regime(data_dir, benchmark_symbol="VNINDEX", as_of_date=as_of_date)

    bg_color = (
        "rgba(16, 185, 129, 0.12)"
        if regime["status"] == "GREEN"
        else ("rgba(245, 158, 11, 0.12)" if regime["status"] == "YELLOW" else "rgba(239, 68, 68, 0.15)")
    )
    border_col = regime["badge_color"]

    vni_chg_cls = "badge-bull" if regime["vni_change_pct"] >= 0 else "badge-bear"

    st.markdown(
        f"""
        <div style="background: {bg_color}; border: 1.5px solid {border_col}; border-radius: 12px; padding: 14px 18px; margin-bottom: 15px; box-shadow: 0 4px 15px rgba(0,0,0,0.25);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                <div>
                    <span style="display: inline-block; background-color: {border_col}; color: #FFFFFF; font-weight: 800; font-size: 0.95rem; padding: 4px 12px; border-radius: 6px; letter-spacing: 0.5px;">
                        {regime['label']}
                    </span>
                    <span style="color: #F8FAFC; margin-left: 12px; font-size: 0.92rem; font-weight: 500;">
                        VN-Index: <b>{regime['vni_close']:,.2f}</b> <span class="{vni_chg_cls}">({regime['vni_change_pct']:+.2f}%)</span>
                    </span>
                    <div style="color: #CBD5E1; font-size: 0.85rem; margin-top: 6px;">
                        💡 <b>Chiến lược:</b> {regime['action_advice']}
                    </div>
                </div>
                <div style="display: flex; gap: 15px; align-items: center;">
                    <div style="text-align: center; background: #0F172A; padding: 6px 14px; border-radius: 8px; border: 1px solid #1E293B;">
                        <div style="font-size: 0.72rem; color: #94A3B8; font-weight: 600;">NGÀY PHÂN PHỐI (25P)</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: {border_col};">{regime['dist_days_count']} ngày</div>
                    </div>
                    <div style="text-align: center; background: #0F172A; padding: 6px 14px; border-radius: 8px; border: 1px solid #1E293B;">
                        <div style="font-size: 0.72rem; color: #94A3B8; font-weight: 600;">% CỔ PHIẾU > MA50</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: {'#10B981' if regime['pct_above_ma50'] >= 50 else '#EF4444'};">{regime['pct_above_ma50']}%</div>
                    </div>
                    <div style="text-align: center; background: #0F172A; padding: 6px 14px; border-radius: 8px; border: 1px solid #1E293B;">
                        <div style="font-size: 0.72rem; color: #94A3B8; font-weight: 600;">% CỔ PHIẾU > MA20</div>
                        <div style="font-size: 1.25rem; font-weight: 800; color: {'#10B981' if regime['pct_above_ma20'] >= 50 else '#F59E0B'};">{regime['pct_above_ma20']}%</div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Khung mở rộng xem chi tiết các ngày phân phối & độ rộng
    with st.expander(
        f"🔍 Bấm để xem chi tiết {regime['dist_days_count']} Ngày Phân Phối & Độ Rộng Thị Trường",
        expanded=False,
    ):
        ec1, ec2 = st.columns([1.8, 1.2])
        with ec1:
            st.markdown(
                f"**Danh sách {len(regime['dist_days_details'])} phiên phân phối trong 25 phiên gần nhất (Chuẩn CANSLIM O'Neil):**"
            )
            if regime["dist_days_details"]:
                dist_table = []
                for d in regime["dist_days_details"]:
                    b_ago = d["bars_ago"]
                    expire_txt = "⚠️ Hết hạn ở phiên tới" if b_ago >= 24 else f"Còn {25 - b_ago} phiên"
                    dist_table.append(
                        {
                            "Ngày Phân Phối": d["date"],
                            "% Giảm Điểm": f"{d['change_pct']:+.2f}%",
                            "Tỷ Lệ Vol vs Phiên Trước": f"{d['vol_ratio']:.2f}x",
                            "Khoảng Cách": f"Cách đây {b_ago} phiên",
                            "Thời Hạn Tự Xóa (25P)": expire_txt,
                        }
                    )
                st.dataframe(
                    pd.DataFrame(dist_table),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("Không có ngày phân phối nào trong 25 phiên gần nhất.")

        with ec2:
            st.markdown("**Độ Rộng & Vị Thế Kỹ Thuật Chỉ Số:**")
            st.markdown(
                f"- **VN-Index:** `{regime['vni_close']:,.2f}` | **MA20:** `{regime['vni_ma20']:,.2f}` ({'✅ Trên MA20' if regime['vni_above_ma20'] else '❌ Dưới MA20'})"
            )
            st.markdown(
                f"- **Đường MA50:** `{regime['vni_ma50']:,.2f}` ({'✅ Trên MA50' if regime['vni_above_ma50'] else '❌ Dưới MA50'})"
            )
            st.markdown(
                f"- **Mẫu cổ phiếu quét:** `{regime.get('stocks_scanned', 100)}` mã thanh khoản cao."
            )
            st.markdown(
                f"- **Tỷ lệ > MA20:** `{regime['pct_above_ma20']}%`"
            )
            st.markdown(
                f"- **Tỷ lệ > MA50:** `{regime['pct_above_ma50']}%` (Ngưỡng an toàn >= 50%)"
            )
            st.caption(
                "💡 *Theo William O'Neil: Ngày phân phối tự xóa sau 25 phiên giao dịch hoặc khi chỉ số tăng vượt đỉnh phiên đó >= 5.0%. Thị trường cần xuất hiện Ngày Bùng Nổ Theo Đà (FTD) để chuyển sang Đèn Vàng/Xanh.*"
            )

    return regime


def render_recommendation_card(
    df_d1: pd.DataFrame,
    vcp_info: Dict[str, Any],
    symbol: str,
    market_regime: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Hiển thị 'Thẻ Khuyến Nghị & Phiếu Lệnh Tổng Hợp' với giao diện Dashboard Fintech:
    - Action Badge (MUA MẠNH, MUA THĂM DÒ, THEO DÕI, CẢNH BÁO HẠ TỶ TRỌNG, BÁN)
    - Progress Bar & Confluence Score (0 - 100 điểm)
    - 3 Thẻ Metric Mức Giá Hành Động: Entry, Stop Loss (theo LPS), Take Profit TP1 (1:2)
    - Checklist 5 yếu tố định lượng (Trend, VSA & Vol Slope, Mansfield RS, VCP, Orderflow/CVD)
    - Đoạn tóm tắt nhận định bằng tiếng Việt dứt khoát, dễ hiểu.
    """
    rec = generate_stock_recommendation(df_d1, symbol=symbol, vcp_info=vcp_info, market_regime=market_regime)

    score_val = rec["score"]
    action_col = rec["action_color"]
    action_badge = rec["action_badge"]

    # Header Card Khuyến Nghị & Điểm Confluence
    rec_c1, rec_c2 = st.columns([1.3, 2.7])
    with rec_c1:
        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #131B2E 0%, #0F172A 100%); padding: 18px 22px; border-radius: 12px; border: 1.5px solid {action_col}; box-shadow: 0 4px 15px rgba(0,0,0,0.3); height: 100%;">
                <div style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.8px; color: #94A3B8; font-weight: 600;">
                    🎯 KẾT LUẬN KHUYẾN NGHỊ ĐỊNH LƯỢNG
                </div>
                <div style="margin: 8px 0 12px 0;">
                    <span style="display: inline-block; background-color: {action_col}22; color: {action_col}; font-size: 1.25rem; font-weight: 800; padding: 6px 14px; border-radius: 8px; border: 1.5px solid {action_col}; letter-spacing: 0.5px;">
                        {action_badge}
                    </span>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 4px;">
                    <span style="font-size: 0.88rem; color: #CBD5E1;">Điểm Hội Tụ (Confluence Score):</span>
                    <span style="font-size: 1.45rem; font-weight: 800; color: {action_col};">{score_val}<span style="font-size: 0.9rem; color: #64748B;">/100</span></span>
                </div>
                <div style="background-color: #1E293B; height: 10px; border-radius: 5px; overflow: hidden; margin-bottom: 12px;">
                    <div style="background: linear-gradient(90deg, #3B82F6 0%, {action_col} 100%); width: {rec['score_pct']*100:.1f}%; height: 100%; border-radius: 5px;"></div>
                </div>
                <div style="font-size: 0.82rem; color: #94A3B8; line-height: 1.45;">
                    {rec['summary_text']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with rec_c2:
        # 3 Thẻ Metric Mức Giá Hành Động (Phiếu Lệnh Kỹ Thuật)
        p_c1, p_c2, p_c3 = st.columns(3)
        with p_c1:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1E293B; border-left: 4px solid #00E5FF; padding: 12px 14px; border-radius: 8px; text-align: center;">
                    <div style="font-size: 0.78rem; color: #94A3B8; font-weight: 600;">📍 GIÁ VÀO LỆNH (ENTRY)</div>
                    <div style="font-size: 1.5rem; font-weight: 800; color: #F8FAFC; margin: 4px 0;">{rec['entry_price']:,.2f}</div>
                    <div style="font-size: 0.78rem; color: #38BDF8;">Giá thị trường hiện tại</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with p_c2:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1E293B; border-left: 4px solid #EF4444; padding: 12px 14px; border-radius: 8px; text-align: center;">
                    <div style="font-size: 0.78rem; color: #94A3B8; font-weight: 600;">🛑 GIÁ CẮT LỖ (STOP LOSS)</div>
                    <div style="font-size: 1.5rem; font-weight: 800; color: #EF4444; margin: 4px 0;">{rec['sl_price']:,.2f}</div>
                    <div style="font-size: 0.78rem; color: #FCA5A5;"><b>-{rec['sl_pct']:.2f}%</b> ({rec['sl_ref_type'][:20]})</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with p_c3:
            st.markdown(
                f"""
                <div style="background-color: #111827; border: 1px solid #1E293B; border-left: 4px solid #10B981; padding: 12px 14px; border-radius: 8px; text-align: center;">
                    <div style="font-size: 0.78rem; color: #94A3B8; font-weight: 600;">🎯 MỤC TIÊU CHỐT LỜI (TP1)</div>
                    <div style="font-size: 1.5rem; font-weight: 800; color: #10B981; margin: 4px 0;">{rec['tp1_price']:,.2f}</div>
                    <div style="font-size: 0.78rem; color: #6EE7B7;"><b>+{rec['tp1_pct']:.2f}%</b> (R:R chuẩn 1:{rec['rr_ratio']})</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Checklist 5 yếu tố định lượng
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        check_items_html = []
        for chk in rec["criteria_checklist"]:
            icon = "✅" if chk["pass"] else "⚪"
            score_badge_col = "#10B981" if chk["pass"] else "#64748B"
            item_html = (
                f'<div style="display: flex; justify-content: space-between; align-items: center; padding: 6px 8px; border-bottom: 1px solid #1E293B; font-size: 0.83rem;">'
                f'<span style="color: #E2E8F0;">{icon} <b>{chk["name"]}</b>: <span style="color: #94A3B8;">{chk["detail"]}</span></span>'
                f'<span style="font-weight: 700; color: {score_badge_col}; font-family: monospace;">{chk["score"]}/{chk["max_score"]}đ</span>'
                f'</div>'
            )
            check_items_html.append(item_html)

        inner_items = "".join(check_items_html)
        container_html = (
            f'<div style="background-color: #0F172A; border: 1px solid #1E293B; border-radius: 8px; padding: 6px 12px;">'
            f'{inner_items}'
            f'</div>'
        )
        st.markdown(container_html, unsafe_allow_html=True)

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

    # Khối Kịch bản Hành Động Phiên Kế Tiếp (Next-Session Forward Triggers)
    triggers = generate_next_session_triggers(
        df_d1,
        symbol=symbol,
        current_rec=rec.get("action", "THEO DÕI"),
        risk_metrics=rec,
    )
    if triggers and "breakout_trigger" in triggers:
        bo = triggers["breakout_trigger"]
        pb = triggers["pullback_trigger"]
        cn = triggers["cancel_trigger"]
        bo_desc = bo.get("desc", "").replace("$\\rightarrow$", "→")
        pb_desc = pb.get("desc", "").replace("$\\rightarrow$", "→")
        cn_desc = cn.get("desc", "").replace("$\\rightarrow$", "→")

        # Chuyển **text** sang <b>text</b> cho HTML
        import re as _re_trig
        bo_desc = _re_trig.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", bo_desc)
        pb_desc = _re_trig.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", pb_desc)
        cn_desc = _re_trig.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", cn_desc)

        st.markdown(
            f"""
            <div style="background: linear-gradient(135deg, #0F172A 0%, #131B2E 100%); border: 1px solid #1E293B; border-left: 4px solid #38BDF8; border-radius: 10px; padding: 14px 18px; margin-bottom: 14px;">
                <div style="font-size: 0.92rem; font-weight: 800; color: #38BDF8; letter-spacing: 0.4px; margin-bottom: 10px;">
                    🎯 KỊCH BẢN HÀNH ĐỘNG PHIÊN KẾ TIẾP (NEXT-SESSION ACTION TRIGGERS)
                </div>
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px;">
                    <div style="background-color: #111827; border: 1px solid #1E293B; border-top: 3px solid #10B981; border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.82rem; font-weight: 700; color: #34D399; margin-bottom: 6px;">{bo.get('title', '')}</div>
                        <div style="font-size: 0.82rem; color: #CBD5E1; line-height: 1.45;">{bo_desc}</div>
                    </div>
                    <div style="background-color: #111827; border: 1px solid #1E293B; border-top: 3px solid #F59E0B; border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.82rem; font-weight: 700; color: #FBBF24; margin-bottom: 6px;">{pb.get('title', '')}</div>
                        <div style="font-size: 0.82rem; color: #CBD5E1; line-height: 1.45;">{pb_desc}</div>
                    </div>
                    <div style="background-color: #111827; border: 1px solid #1E293B; border-top: 3px solid #EF4444; border-radius: 8px; padding: 10px 12px;">
                        <div style="font-size: 0.82rem; font-weight: 700; color: #F87171; margin-bottom: 6px;">{cn.get('title', '')}</div>
                        <div style="font-size: 0.82rem; color: #CBD5E1; line-height: 1.45;">{cn_desc}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    return rec


def render_risk_management_tool(
    df_d1: pd.DataFrame,
    symbol: str,
    key_prefix: str = "tab1",
    rec_info: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Hiển thị Công cụ Tính toán Quy mô Lệnh & Quản trị Rủi ro (Position Sizing & R:R Planner)
    ngay bên dưới biểu đồ Đa tầng trong Tab 1 hoặc tại Bước 4 (Position Sizing).
    Khóa logic phòng thủ nếu khuyến nghị là CẢNH BÁO HẠ TỶ TRỌNG hoặc BÁN / ĐỨNG NGOÀI.
    """
    if df_d1 is None or df_d1.empty:
        return

    default_entry = round(float(df_d1["close"].iloc[-1]), 2)
    sl_suggestion = suggest_sl_from_vsa(df_d1, entry_price=default_entry, max_sl_pct=8.0)
    default_sl = sl_suggestion["suggested_sl"]

    # Xác định khuyến nghị hiện tại từ signal_generator
    if rec_info is None:
        rec_info = generate_stock_recommendation(df_d1, symbol=symbol)

    action_rec = str(rec_info.get("action", "")).upper()
    is_defensive_mode = bool(
        "CẢNH BÁO HẠ TỶ TRỌNG" in action_rec
        or "BÁN" in action_rec
        or "PHÒNG THỦ" in action_rec
        or "ĐỨNG NGOÀI" in action_rec
    )

    expander_title = (
        f"🛡️ Kế Hoạch Quản Trị Phòng Thủ & Hạ Tỷ Trọng Vị Thế — {symbol} (Defensive Risk Management)"
        if is_defensive_mode
        else f"🛡️ Công Cụ Tính Toán Quy Mô Lệnh & Quản Trị Rủi Ro — {symbol} (Position Sizing & R:R Planner)"
    )

    with st.expander(expander_title, expanded=True):
        if is_defensive_mode:
            st.warning(
                f"⚠️ **CẢNH BÁO PHÒNG THỦ & BẢO TOÀN VỐN:** Cổ phiếu {symbol} đang ở trạng thái "
                f"**{rec_info.get('action_badge', action_rec)}** (Confluence Score: {rec_info.get('score', 0)}/100). "
                f"Hệ thống đã tự động khóa mở vị thế mua mới và chuyển sang Kịch Bản Phòng Thủ 4 Bước."
            )
        else:
            st.caption(
                f"💡 **Gợi ý Cắt lỗ tự động từ VSA:** `{default_sl:,.2f}` (**-{sl_suggestion['sl_pct']:.2f}%**) — "
                f"Tham chiếu: *{sl_suggestion['reference_type']}* (Đáy tham chiếu: `{sl_suggestion['reference_low']:,.2f}`, "
                f"khống chế tối đa không quá `-8.0%`)."
            )

        rm_c1, rm_c2, rm_c3, rm_c4, rm_c5 = st.columns([1.25, 1.0, 1.0, 1.0, 1.0])
        with rm_c1:
            nav_million = st.number_input(
                "💰 Tổng NAV Tài khoản (Triệu VNĐ):",
                min_value=10.0,
                max_value=500_000.0,
                value=1_000.0,
                step=50.0,
                key=f"{key_prefix}_rm_nav_{symbol}",
                help="Tổng vốn ròng (NAV) của tài khoản tính theo đơn vị Triệu VNĐ (ví dụ: 1,000 = 1 Tỷ VNĐ).",
            )
            nav_vnd = float(nav_million) * 1_000_000.0

        with rm_c2:
            risk_pct = st.number_input(
                "⚠️ Rủi ro chấp nhận / Lệnh (% NAV):",
                min_value=0.25,
                max_value=10.0,
                value=1.5,
                step=0.25,
                key=f"{key_prefix}_rm_risk_pct_{symbol}",
                help="Tỷ lệ % tổng NAV tối đa bạn chấp nhận mất nếu lệnh này chạm Stop-Loss (Chuẩn Minervini: 1.0% - 2.0%).",
            )

        with rm_c3:
            max_alloc_pct = st.number_input(
                "🔒 Trần phân bổ 1 mã (% NAV):",
                min_value=5.0,
                max_value=100.0,
                value=25.0,
                step=5.0,
                key=f"{key_prefix}_rm_alloc_cap_{symbol}",
                help="Tỷ trọng vốn tối đa giải ngân vào 1 cổ phiếu để tránh rủi ro tập trung (Mặc định: 25% NAV).",
            )

        with rm_c4:
            entry_input = st.number_input(
                "🎯 Giá vào lệnh - Entry (Nghìn đ):",
                min_value=0.5,
                max_value=2_000.0,
                value=float(default_entry),
                step=0.1,
                format="%.2f",
                key=f"{key_prefix}_rm_entry_{symbol}",
            )

        with rm_c5:
            # Cập nhật lại SL gợi ý nếu người dùng thay đổi Entry
            dynamic_sl_info = suggest_sl_from_vsa(df_d1, entry_price=float(entry_input), max_sl_pct=8.0)
            sl_input = st.number_input(
                "🛑 Giá cắt lỗ - Stop Loss (Nghìn đ):",
                min_value=0.1,
                max_value=2_000.0,
                value=float(dynamic_sl_info["suggested_sl"]),
                step=0.1,
                format="%.2f",
                key=f"{key_prefix}_rm_sl_{symbol}",
            )

        pos_res = calculate_position_size(
            nav=nav_vnd,
            risk_per_trade_pct=float(risk_pct),
            entry_price=float(entry_input),
            stop_loss_price=float(sl_input),
            max_portfolio_alloc_pct=float(max_alloc_pct),
            lot_size=100,
            rr_tp1=2.0,
            rr_tp2=3.0,
        )

        if not pos_res["is_valid"]:
            st.error(f"⚠️ {pos_res['error_msg']}")
            return

        mc1, mc2, mc3, mc4 = st.columns(4)
        cap_note = (
            f"Đã khống chế bởi trần {max_alloc_pct:.0f}% NAV"
            if pos_res["is_capped_by_alloc"]
            else f"Tối ưu theo mức rủi ro {risk_pct:.2f}% NAV"
        )

        with mc1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">1. KHỐI LƯỢNG KHUYẾN NGHỊ (LÔ 100)</div>
                    <div class="metric-value" style="color:#00E5FF;">
                        {pos_res['recommended_shares']:,} CP
                    </div>
                    <div class="metric-sub">Chia 2 nhịp: <b>{pos_res['recommended_shares']//2:,} CP / nhịp</b></div>
                    <div class="metric-sub" style="color:#94A3B8;">({cap_note})</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with mc2:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">2. TỔNG GIÁ TRỊ ĐẦU TƯ</div>
                    <div class="metric-value" style="color:#F8FAFC;">
                        {pos_res['position_value_vnd']:,.0f} đ
                    </div>
                    <div class="metric-sub">Tỷ trọng danh mục: <span class="badge-info">{pos_res['portfolio_alloc_pct']:.2f}% NAV</span></div>
                    <div class="metric-sub">Trên tổng NAV: <b>{nav_vnd:,.0f} đ</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with mc3:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">3. SỐ TIỀN RỦI RO TỐI ĐA (SL -{pos_res['sl_pct']:.2f}%)</div>
                    <div class="metric-value" style="color:#FF5252;">
                        -{pos_res['actual_risk_vnd']:,.0f} đ
                    </div>
                    <div class="metric-sub">Tương đương: <span class="badge-bear">-{pos_res['actual_risk_nav_pct']:.2f}% NAV</span></div>
                    <div class="metric-sub">Ngưỡng cắt lỗ: <b>{sl_input:,.2f}</b> (Hạn mức: {pos_res['max_risk_allowed_vnd']:,.0f} đ)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with mc4:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">4. KỲ VỌNG LÃI TP1 (1:2) & TP2 (1:3)</div>
                    <div class="metric-value" style="color:#00E676;">
                        +{pos_res['tp1_profit_vnd']:,.0f} đ
                    </div>
                    <div class="metric-sub">🎯 <b>TP1 (1:2): {pos_res['tp1_price']:,.2f}</b> (+{pos_res['tp1_pct']:.2f}%)</div>
                    <div class="metric-sub">🚀 <b>TP2 (1:3): {pos_res['tp2_price']:,.2f}</b> (+{pos_res['tp2_pct']:.2f}% → <b>+{pos_res['tp2_profit_vnd']:,.0f} đ</b>)</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
        if is_defensive_mode:
            st.markdown("##### 🛡️ Kế Hoạch Quản Trị Phòng Thủ & Hạ Tỷ Trọng 4 Bước Chuẩn Kỷ Luật")
            defensive_plan = generate_defensive_plan(
                entry_price=float(entry_input),
                stop_loss_price=float(sl_input),
                tp1_price=float(pos_res["tp1_price"]),
                reference_type=dynamic_sl_info.get("reference_type", "Đáy kỹ thuật"),
            )
            st.dataframe(pd.DataFrame(defensive_plan), use_container_width=True, hide_index=True)
        else:
            st.markdown("##### 📋 Bảng Kế Hoạch Giải Ngân & Chốt Lời 4 Bước Chuẩn Kỷ Luật")
            st.dataframe(pd.DataFrame(pos_res["execution_plan"]), use_container_width=True, hide_index=True)

        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        if not is_defensive_mode:
            save_btn_c1, save_btn_c2 = st.columns([1.5, 2.5])
            with save_btn_c1:
                save_trade = st.button(
                    "📝 Lưu vị thế này vào Sổ Giao Dịch",
                    type="primary",
                    key=f"{key_prefix}_btn_save_trade_{symbol}",
                    help="Lưu mã, giá vào lệnh, khối lượng lô 100, Stop Loss và Take Profit vào data/portfolio_positions.csv",
                )
                if save_trade:
                    rr_tp1_val = pos_res.get("rr_tp1", 2.0)
                    trade_res = add_position(
                        symbol=symbol,
                        entry_price=entry_input,
                        shares=pos_res["recommended_shares"],
                        stop_loss=sl_input,
                        tp1=pos_res["tp1_price"],
                        tp2=pos_res["tp2_price"],
                        notes=f"Lệnh tự động từ Tab 1 | R:R 1:{rr_tp1_val}",
                    )
                    if trade_res.get("success"):
                        st.session_state["pending_sop_mode"] = "💼 BƯỚC 5: Sổ Lệnh Thực Chiến"
                        st.session_state["portfolio_saved_msg"] = (
                            f"✅ Đã đồng ý & lưu thành công vị thế **{symbol}** "
                            f"({pos_res['recommended_shares']:,} CP @ {entry_input:,.2f}) vào Sổ Giao Dịch Thực Chiến!"
                        )
                        st.rerun()
                    else:
                        st.error(f"❌ {trade_res.get('message')}")
        else:
            st.info(
                f"🔒 **Khóa Chiều Mua Mới:** Nút 'Lưu vị thế này vào Sổ Giao Dịch' đã tạm ẩn vì {symbol} đang trong diện "
                f"khuyến nghị phòng thủ/hạ tỷ trọng. Vui lòng theo dõi chờ tín hiệu cân bằng nền giá trước khi mở vị thế."
            )


# ==============================================================================
# CHƯƠNG TRÌNH CHÍNH (MAIN APPLICATION)
# ==============================================================================
def main() -> None:
    cloud_res: Dict[str, Any] = {}
    if not IS_LOCAL_DATA:
        cloud_file_id = get_gdrive_eod_file_id()
        cloud_res = ensure_cloud_eod(DATA_DIR, cloud_file_id)
        if cloud_res.get("extracted"):
            cached_scan_symbols.clear()
        if cloud_res.get("status") in ("missing_file_id", "error"):
            st.warning(f"☁️ Chế độ Cloud: {cloud_res.get('error', 'Không thể đồng bộ dữ liệu EOD từ Google Drive.')}")

    latest_system_date_str = dt.date.today().strftime("%Y-%m-%d")
    latest_system_date_ts = pd.to_datetime("today")
    if "selected_symbol" not in st.session_state:
        st.session_state["selected_symbol"] = "FPT"

    # Kiểm tra yêu cầu chuyển bước tác chiến SOP từ các nút bấm 1-click
    if "pending_sop_mode" in st.session_state and st.session_state["pending_sop_mode"]:
        st.session_state["workflow_sop_mode"] = st.session_state["pending_sop_mode"]
        st.session_state["pending_sop_mode"] = None

    # Tự động kiểm chứng lịch sử đánh giá và cập nhật Bộ Não Playbook (1 lần mỗi session)
    if "playbook_audited" not in st.session_state:
        try:
            auditor = AutoPlaybookAuditor()
            auditor.audit_historical_evaluations(data_dir=DATA_DIR)
            st.session_state["playbook_audited"] = True
        except Exception:
            pass

    # --------------------------------------------------------------------------
    # SIDEBAR: ĐIỀU KHIỂN CHẾ ĐỘ, CHỌN MÃ CỔ PHIẾU & TÙY CHỈNH THÔNG SỐ MA
    # --------------------------------------------------------------------------
    with st.sidebar:
        st.markdown("## ⚡ VSA - VCP PRO TERMINAL")
        st.caption("Hệ thống Phân tích Đa Tầng Dữ liệu FireAnt")

        data_dir_input = st.text_input(
            "📂 Thư mục dữ liệu FireAnt:",
            value=str(DATA_DIR),
            help="Đường dẫn thư mục chứa các file .csv, .xlsx hoặc AmiBroker/EOD của FireAnt.",
        )

        col_ref1, col_ref2 = st.columns([1.6, 1.4])
        with col_ref1:
            if st.button("🔄 Làm mới dữ liệu", help="Xóa bộ nhớ đệm (Cache) để cập nhật ngay lập tức các phiên giao dịch mới nhất từ FireAnt EOD", use_container_width=True):
                st.cache_data.clear()
                st.toast("Đã làm mới dữ liệu từ FireAnt thành công!", icon="✅")
                st.rerun()
        with col_ref2:
            st.caption("Bấm khi FireAnt vừa cập nhật EOD")

        if not IS_LOCAL_DATA:
            if st.button(
                "🔄 Cập nhật dữ liệu Drive",
                help="Tải lại file eod_latest.zip mới nhất từ Google Drive về môi trường Cloud",
                use_container_width=True,
            ):
                ensure_cloud_eod.clear()
                st.cache_data.clear()
                st.toast("Đang tải lại dữ liệu EOD từ Google Drive...", icon="☁️")
                st.rerun()
            if cloud_res.get("synced_at"):
                st.caption(f"☁️ Đã đồng bộ Drive lúc: {cloud_res['synced_at']}")

        symbols_map = cached_scan_symbols(data_dir_input)
        if not symbols_map and not IS_LOCAL_DATA:
            cached_scan_symbols.clear()
            symbols_map = cached_scan_symbols(data_dir_input)
        all_symbols = list(symbols_map.keys())

        if not all_symbols:
            st.error(f"Không tìm thấy dữ liệu cổ phiếu trong `{data_dir_input}`.")
            st.stop()

        mode = st.radio(
            "🧭 Hành trình tác chiến SOP:",
            options=[
                "Tuần tự 5 Bước (Mặc định)",
                "🚦 BƯỚC 1: Thị Trường & Ngành",
                "🎯 BƯỚC 2: Tầm Soát Dẫn Sóng",
                "🔬 BƯỚC 3: Phân Tích Đa Tầng & AI",
                "🛡️ BƯỚC 4: Đi Tiền & Rủi Ro",
                "💼 BƯỚC 5: Sổ Lệnh Thực Chiến",
            ],
            key="workflow_sop_mode",
        )

        with st.sidebar.expander("📋 CHECKLIST TÁC NGHIỆP 5 BƯỚC", expanded=False):
            st.markdown(r"""
**🚦 BƯỚC 1: XU HƯỚNG & NGÀNH**
* [ ] **1.1 Đèn Giao Thông VNI:** Đỏ = Ngừng mua; Vàng = Tối đa 50% vốn; Xanh = 100% vốn.
* [ ] **1.2 RRG Nhóm Ngành:** Ưu tiên ngành ở pha 🟢 Dẫn Dắt hoặc 🔵 Cải Thiện.

**🎯 BƯỚC 2: TẦM SOÁT DẪN SÓNG**
* [ ] **2.1 Săn Mã Kháng VNI:** Tìm mã tạo đáy trước $\ge 3$ phiên hoặc nâng đáy (Higher Low).
* [ ] **2.2 Bộ Lọc VSA / VCP:** Bắt điểm mua an toàn LPS, Test Cung, Spring (loại bỏ mã dưới MA200).
* [ ] **2.3 Lưu Radar T+5:** Bấm tick chọn lưu vào Radar để theo dõi kiểm chứng bứt phá vs bán bù.

**🔬 BƯỚC 3: PHÂN TÍCH ĐA TẦNG & AI**
* [ ] **3.1 Soi Nến Bar-by-Bar:** Đối soát Volume Delta, nến cạn cung (NS) vs tăng thiếu cầu (ND).
* [ ] **3.2 Chạy AI Multi-Agent:** Đọc kỹ góc nhìn Phản biện rủi ro (Devil's Advocate) trước khi mở lệnh.

**🛡️ BƯỚC 4: ĐI TIỀN & RỦI RO**
* [ ] **4.1 Định Cỡ Lệnh (NAV):** Nhập NAV, khống chế rủi ro $\le 1.5\%$ NAV và cắt lỗ $\le 7 - 8\%$.
* [ ] **4.2 Khóa Tỷ Lệ R:R:** Bắt buộc $R:R \ge 1.5 : 1$ theo TP1. Nếu R:R mỏng $\rightarrow$ kéo Buy Zone lùi sâu.

**💼 BƯỚC 5: SỔ LỆNH THỰC CHIẾN**
* [ ] **5.1 Lưu Vị Thế:** Nhấn "Lưu vào Sổ Giao Dịch" để đưa vào hệ thống theo dõi tự động.
* [ ] **5.2 Đèn Báo TP/SL:** Chốt lời 50% tại TP1 (+7%), chốt hết tại TP2 (+15%), cắt dứt khoát tại SL.
""")

        st.markdown("---")
        st.markdown("### ⭐ Danh Mục Theo Dõi Nhanh (Watchlist)")
        current_wl = get_watchlist()
        if current_wl:
            wl_cols = st.columns(4)
            for i, wl_sym in enumerate(current_wl):
                col_target = wl_cols[i % 4]
                with col_target:
                    is_active = (wl_sym == st.session_state["selected_symbol"])
                    btn_label = f"🔥 {wl_sym}" if is_active else wl_sym
                    if st.button(btn_label, key=f"sidebar_wl_btn_{wl_sym}", use_container_width=True):
                        st.session_state["selected_symbol"] = wl_sym
                        st.rerun()
        else:
            st.caption("Chưa có mã trong Watchlist.")

        st.markdown("---")
        st.markdown("### 🎯 Bộ Chọn Cổ Phiếu & Chu Kỳ MA")

        # Ưu tiên chọn mã cổ phiếu 3 ký tự lên đầu danh sách
        preferred_list = [s for s in all_symbols if len(s) == 3 and s.isalpha()]
        other_list = [s for s in all_symbols if s not in preferred_list]
        ordered_symbols = preferred_list + other_list

        default_sym = st.session_state["selected_symbol"]
        if default_sym not in ordered_symbols:
            default_sym = "FPT" if "FPT" in ordered_symbols else ordered_symbols[0]

        selected_symbol = st.selectbox(
            "Mã cổ phiếu phân tích:",
            options=ordered_symbols,
            index=ordered_symbols.index(default_sym),
        )
        st.session_state["selected_symbol"] = selected_symbol

        col_ma1, col_ma2 = st.columns(2)
        with col_ma1:
            ma_fast = st.number_input("Chu kỳ MA ngắn:", min_value=5, max_value=100, value=20, step=1)
        with col_ma2:
            ma_slow = st.number_input("Chu kỳ MA dài:", min_value=10, max_value=250, value=50, step=5)

        display_bars = st.slider(
            "Số phiên hiển thị trên biểu đồ (D1):",
            min_value=60,
            max_value=300,
            value=130,
            step=10,
        )

        benchmark_sym = st.selectbox(
            "Chỉ số tham chiếu (Mansfield RS):",
            options=["VNINDEX", "VN30", "HNXINDEX"],
            index=0,
        )

        # Lấy dải ngày khả dụng từ chỉ số tham chiếu để thiết lập bộ chọn ngày quá khứ
        bm_meta_df = cached_load_benchmark(data_dir_input, benchmark_sym)
        if bm_meta_df is not None and not bm_meta_df.empty:
            min_avail_date = pd.to_datetime(bm_meta_df["date"].iloc[0]).date()
            max_avail_date = pd.to_datetime(bm_meta_df["date"].iloc[-1]).date()
        else:
            min_avail_date = dt.date(2015, 1, 1)
            max_avail_date = dt.date.today()

        latest_system_date_str = max_avail_date.strftime("%Y-%m-%d")
        latest_system_date_ts = pd.to_datetime(max_avail_date)

        st.markdown("---")
        st.markdown("### 📅 Khai Thác Dữ Liệu Lịch Sử")
        use_global_hist_date = st.checkbox(
            "⏳ Chọn ngày trong quá khứ (Replay)",
            value=False,
            help="Bật để cố định ngày khai thác dữ liệu trong quá khứ cho toàn bộ các Tab, hoặc chọn trực tiếp tại cột 📅 Ngày khai thác trên từng Tab.",
        )
        if use_global_hist_date:
            global_selected_date = st.date_input(
                "Ngày khai thác chung:",
                value=max_avail_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="sidebar_global_as_of_date",
            )
            global_as_of_str = global_selected_date.strftime("%Y-%m-%d")
        else:
            global_selected_date = max_avail_date
            global_as_of_str = ""

        st.markdown("---")
        st.markdown(
            f"📊 **Tổng số mã sẵn sàng:** `{len(all_symbols):,}` mã\n"
            f"📅 **Phiên dữ liệu mới nhất:** `{max_avail_date.strftime('%Y-%m-%d')}`\n\n"
            "💡 **Chú giải chi tiết nhãn VSA:**\n"
            "- 🟢 **`LPS`** *(Last Point of Support)*: **Điểm tựa cuối sau SOS** — Nhịp chỉnh rũ bỏ cạn Vol (Volume Slope dốc xuống < 0) sau phiên nổ SOS nhưng giữ vững trên thân nến SOS.\n"
            "- 🟢 **`SOS`** *(Sign of Strength)*: **Dấu hiệu Sức mạnh** — Nến tăng thân rộng (>1.3x), đóng cửa sát đỉnh (>75%), Vol bùng nổ (>1.5x MA20).\n"
            "- 🔵 **`TEST`** *(Test for Supply)*: **Test Cung rút chân** — Giá nhúng xuống kiểm định nguồn cung trong phiên rồi rút chân đóng cửa nửa trên với Vol cạn.\n"
            "- 🔵 **`NS`** *(No Supply)*: **Cạn cung** — Nến giảm/chỉnh thân hẹp (<0.8x), đóng cửa nửa dưới/giữa nhưng Vol cạn kiệt (<0.75x MA20) và thấp hơn phiên trước.\n"
            "- 🔵 **`EVR-A`** *(Effort vs Result - Absorption)*: **Hấp thụ cung** — Khối lượng đột biến (>=1.5x) với thân nến hẹp (<=0.8x) ở vùng nền/gần MA20-MA50, báo hiệu Smart Money hấp thụ cung trôi nổi.\n"
            "- 🟡 **`SV`** *(Stopping Volume)*: **Khối lượng Dừng giảm** — Nến giảm kèm Vol cực đại (>1.8x) nhưng rút chân (>40%), báo hiệu tổ chức bắt đáy hấp thụ.\n"
            "- 🟠 **`ND`** *(No Demand)*: **Tăng thiếu cầu** — Nến tăng thân hẹp (<0.85x), Vol cạn kiệt (<0.75x MA20) và thấp hơn phiên trước, cảnh báo Smart Money không tham gia đẩy giá.\n"
            "- 🔴 **`EVR-D`** *(Effort vs Result - Dumping)*: **Phân phối ngầm / Cản trên** — Khối lượng đột biến (>=1.5x) nhưng thân nến hẹp (<=0.8x) tại vùng đỉnh 60 phiên hoặc cách xa MA50 (>15%), cảnh báo xả ngầm.\n"
            "- 🔴 **`UT`** *(Upthrust / Buying Climax)*: **Bẫy tăng giá / Cao trào mua** — Giá vượt đỉnh ngắn hạn trong phiên nhưng bị xả ngược đóng cửa sát đáy (<35%) kèm Vol lớn (>1.5x)."
        )

        with st.sidebar.expander("🧭 Cẩm nang Quy trình 6 Bước", expanded=False):
            st.markdown(
                """
| Bước | Thời điểm / Mục tiêu | Thao tác & Lệnh Gemini |
| :---: | :--- | :--- |
| **1** | **Đầu ngày / Vĩ mô biến động** | Gọi `@chuyên-gia-phân-tích-vĩ-mô-hằng-ngày` + `/flash` → Chốt Đèn Vĩ Mô (`Xanh/Vàng/Đỏ`) & trần tỷ trọng. |
| **2** | **Sau phiên (15h30–17h)** | Chạy **App `Kiemcom_chungkhoan`** → Xem Đèn `VN-Index`, RRG 13 ngành & xuất CSV Bước 2. |
| **3** | **Lọc đầu phễu** | Gọi `@doi-soat-7-tieu-chi` (kèm CSV Bước 2 hoặc lấy từ Drive) → Chọn top 3–5 mã (`>= 5/7 ✅`). |
| **4** | **Soi sâu kỹ thuật** | Gọi `@audit-danh-muc` → Kiểm toán Wyckoff/VSA 30 phiên & lên kịch bản hành động. |
| **5** | **Trước khi đặt lệnh mua** | Gọi `@check-co-ban-xuc-tac` (1–5 mã cuối) → Rà KQKD, chất xúc tác & *red flag*. |
| **6** | **Cuối tuần / cuối tháng** | Gọi `@nhat-ky-hau-kiem` → Đối chiếu kỷ luật, tìm lỗi lặp lại. |
| **Phụ** | **Tóm tắt trực quan** | Gọi `@infographic-con-khi` khi cần tóm tắt kịch bản dạng ảnh `4:5`. |
                """
            )
            st.caption("📋 Copy nhanh tên lệnh `@...`:")
            st.code(
                "@chuyên-gia-phân-tích-vĩ-mô-hằng-ngày /flash\n"
                "@doi-soat-7-tieu-chi\n"
                "@audit-danh-muc\n"
                "@check-co-ban-xuc-tac\n"
                "@nhat-ky-hau-kiem\n"
                "@infographic-con-khi",
                language=None,
            )

    # Header chính
    st.markdown(
        f"""
        <div class="header-banner">
            <h3 style="margin:0; color:#F8FAFC;">📈 HỆ THỐNG PHÂN TÍCH ĐỊNH LƯỢNG VSA • VCP • MANSFIELD RS • ORDERFLOW (CVD)</h3>
            <span style="color:#94A3B8; font-size:0.88rem;">
                Nguồn dữ liệu: <code>{data_dir_input}</code> | Mã đang chọn: <b style="color:#00E5FF;">{selected_symbol}</b> | Chế độ: <b>{mode}</b> | Phiên mới nhất: <b>{max_avail_date.strftime('%Y-%m-%d')}</b>
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 1. Thanh chỉ dẫn tiến trình tác chiến SOP 5 Giai Đoạn (Breadcrumb Workflow)
    st.markdown(
        """
        <div style="background-color: #111827; border: 1px solid #1F2937; border-radius: 8px; padding: 10px 16px; margin-bottom: 20px; text-align: center;">
            <span style="color: #00E5FF; font-weight: 600;">🚦 BƯỚC 1: Thị Trường & Ngành</span>
            <span style="color: #64748B; margin: 0 10px;">➔</span>
            <span style="color: #00E5FF; font-weight: 600;">🎯 BƯỚC 2: Tầm Soát Dẫn Sóng</span>
            <span style="color: #64748B; margin: 0 10px;">➔</span>
            <span style="color: #00E5FF; font-weight: 600;">🔬 BƯỚC 3: Phân Tích Đa Tầng & AI</span>
            <span style="color: #64748B; margin: 0 10px;">➔</span>
            <span style="color: #00E5FF; font-weight: 600;">🛡️ BƯỚC 4: Đi Tiền & Rủi Ro</span>
            <span style="color: #64748B; margin: 0 10px;">➔</span>
            <span style="color: #00E5FF; font-weight: 600;">💼 BƯỚC 5: Sổ Lệnh Thực Chiến</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Hiển thị Banner Đèn Giao Thông Toàn Thị Trường (Market Regime Traffic Light)
    market_regime_info = render_market_regime_banner(
        data_dir=Path(data_dir_input),
        as_of_date=global_as_of_str,
    )

    with st.expander("📖 Cẩm Nang Giải Thích Chi Tiết Ý Nghĩa & Hành Động Với Các Nhãn Nến VSA (LPS, SOS, TEST, NS, EVR-A, SV, ND, EVR-D, UT)", expanded=False):
        st.markdown(
            """
            | Ký Hiệu | Tên Đầy Đủ (Wyckoff / VSA) | Đặc Điểm Định Lượng (Giá & Khối Lượng) | Ý Nghĩa Cung - Cầu & Hành Động Giao Dịch |
            | :---: | :--- | :--- | :--- |
            | **`LPS`** | **Last Point of Support** *(Điểm mua sau SOS)* | Xuất hiện sau phiên **SOS** `1–8` phiên; nhịp chỉnh có đường xu hướng khối lượng dốc xuống (`Volume Slope < 0`), Vol cạn (`< 0.85x MA20`), giá đóng cửa giữ vững trên `35%` thân nến SOS. | **Tín hiệu Mua an toàn nhất (Chuẩn Wyckoff):** Xác nhận nguồn cung đeo bám sau phiên bứt phá đã bị hấp thụ hết. Điểm vào lệnh tối ưu với Stop-loss ngay dưới đáy thân nến SOS. |
            | **`SOS`** | **Sign of Strength / Breakout** *(Dấu hiệu Sức mạnh)* | Nến tăng thân rộng (`Spread > 1.3x`), đóng cửa sát đỉnh (`Close Pos >= 75%`), Khối lượng bùng nổ (`Vol >= 1.5x MA20`). | **Dòng tiền thông minh (Smart Money) chủ động đẩy giá:** Mở vị thế mua theo đà bứt phá (đặc biệt khi vượt đường kháng cự **VCP Pivot**), hoặc chờ nhịp chỉnh **LPS** kế tiếp để gia tăng tỷ trọng. |
            | **`TEST`** | **Test for Supply** *(Kiểm định Cung rút chân)* | Giá nhúng xuống dưới đáy phiên trước trong phiên nhưng rút chân đóng cửa ở nửa trên (`>= 45%`), thanh khoản cạn kiệt (`Vol < 0.75x MA20`) và thấp hơn phiên trước. | **Kiểm tra nguồn cung thành công:** Tổ chức ép giá xuống thử lửa nhưng không còn ai bán ra. Thường xuất hiện ngay trước phiên nổ **SOS**. |
            | **`NS`** | **No Supply** *(Nến Cạn cung)* | Nến giảm nhẹ hoặc chỉnh với biên độ hẹp (`Spread <= 0.8x`), khối lượng cạn kiệt (`Vol < 0.75x MA20`) và nhỏ hơn phiên liền trước. | **Áp lực bán đã cạn kiệt trong ngắn hạn:** Nếu xuất hiện trong nền co hẹp **VCP** hoặc trên đường MA20/MA50 dốc lên là tín hiệu gom hàng sớm. |
            | **`EVR-A`** | **EVR - Hấp thụ cung (Absorption)** *(Nỗ lực hấp thụ tại nền)* | Khối lượng đột biến (`Vol >= 1.5x MA20`) nhưng thân nến hẹp (`Spread <= 0.8x`), xuất hiện ở vùng nền tích lũy hoặc gần MA20/MA50. | **Dòng tiền lớn âm thầm gom & hấp thụ cung cản:** Smart Money chấp nhận mua hết lượng hàng trôi nổi tại nền trước khi đánh thốc vượt cản. |
            | **`SV`** | **Stopping Volume** *(Khối lượng Dừng giảm)* | Nến giảm giá sau một nhịp rơi nhưng Khối lượng nổ cực đại (`Vol > 1.8x MA20`) kèm râu dưới rút chân đóng cửa `> 40%` biên độ nến. | **Dòng tiền lớn bắt đáy hấp thụ lực bán tháo (Panic Selling):** Chưa vội mua đuổi ngay mà chờ giá tái kiểm định (Secondary Test / Test Cung Vol thấp) để xác nhận tạo đáy. |
            | **`ND`** | **No Demand (Tăng thiếu cầu)** *(Chuẩn Tom Williams)* | Nến tăng hoặc giữ giá (`Close >= Open` & `Close >= Prev Close`), thân hẹp (`Spread < 0.85x`), Vol cạn kiệt (`Vol < 0.75x MA20` & `< Prev Vol`). | **Cảnh báo hồi phục thiếu cầu (Bull Trap tiềm ẩn):** Giá tăng nhẹ nhưng Smart Money không tham gia đẩy giá. Thận trọng không mua đuổi nếu xuất hiện ở nhịp hồi yếu. |
            | **`EVR-D`** | **EVR - Phân phối ngầm (Dumping)** *(Cản trên vùng đỉnh)* | Khối lượng đột biến (`Vol >= 1.5x MA20`) nhưng thân nến hẹp (`Spread <= 0.8x`), nằm trong vùng `5%` sát đỉnh 60 phiên hoặc cao hơn `MA50 > 15%`. | **Cảnh báo Phân phối ngầm ở vùng đỉnh:** Nỗ lực đẩy giá lớn nhưng bị lượng cung xả ngầm của tổ chức chặn bán quyết liệt. Ưu tiên chốt lời từng phần. |
            | **`UT`** | **Upthrust / Buying Climax** *(Bẫy tăng giá / Cao trào mua)* | Giá hưng phấn vượt đỉnh 10 phiên trong phiên nhưng cuối phiên bị bán dội ngược đóng cửa sát đáy (`Close Pos < 35%`) kèm Khối lượng lớn (`Vol >= 1.5x MA20`). | **Cảnh báo Phân phối hoặc Rũ bỏ gắt:** Lực cung chốt lời của tổ chức áp đảo lực cầu FOMO. **Tuyệt đối không mua đuổi**, ưu tiên hạ tỷ trọng hoặc chốt lời bảo toàn thành quả. |
            """
        )

    with st.expander("🧭 Hướng Dẫn Sử Dụng Nhanh Hệ Thống Theo Quy Trình SOP 5 Bước Khai Thác Thực Chiến", expanded=False):
        st.markdown(
            r"""
            #### 📖 Quy Trình Khai Thác Chuẩn 5 Giai Đoạn (5-Step SOP Workflow)
            1. **🚦 BƯỚC 1: Thị Trường & Ngành (Market & Sector Macro):**
               - Quan sát Banner Đèn Giao Thông trên cùng: Nếu Đèn Đỏ thì ưu tiên phòng thủ & quản trị rủi ro; nếu Đèn Vàng/Xanh thì tìm kiếm cơ hội.
               - Mở **Bản Đồ Xoay Vòng Dòng Tiền & Ngành (RRG)** kiểm tra nhóm ngành đang ở góc phần tư `Leading` (Dẫn dắt) hoặc `Improving` (Cải thiện đi lên) để chọn đúng dòng thiên thời.
            2. **🎯 BƯỚC 2: Tầm Soát Dẫn Sóng (Screening & Leadership):**
               - **🛡️ Cổ Phiếu Đề Kháng & Radar T+5:** Quét các mã giữ nhịp $\ge 75\%$, nâng đáy trước VNI và cạn cung khi rung lắc; lưu vào Radar T+5 để kiểm chứng.
               - **🔍 Bảng Quét Tín Hiệu VSA - VCP:** Tìm điểm mua chuẩn `LPS (Sau SOS)`, `Test Cung`, `No Supply`, `EVR-A` hoặc `SOS Breakout` có `Mansfield RS > 0`.
               - **🚀 Tạo Đáy Trước VN-Index:** Lọc các siêu cổ phiếu dừng rơi và tạo đáy đi lên trước VN-Index từ 1 đến $\ge 3$ phiên.
               - **🌊 NN Mua Ròng & Cầu Chủ Động Tuần:** Lọc cổ phiếu được Khối ngoại mua ròng và Cầu chủ động (CVD Delta) áp đảo.
               - **📈 Trên MA100 & MA200:** Lọc cổ phiếu duy trì xu hướng tăng trung - dài hạn (Stage 2 Uptrend).
            3. **🔬 BƯỚC 3: Phân Tích Đa Tầng & AI (Deep-Dive & Multi-Agent):**
               - **📊 Phân Tích Đa Tầng D1:** Soi chi tiết 4 tầng dữ liệu (Nến VSA, Cung Cầu Orderflow CVD, Khối Ngoại, Mansfield RS 52 tuần) & Điểm hội tụ Confluence Score (0–100 điểm).
               - **⏱️ Đa Khung Thời Gian W1 vs D1:** Đối chiếu xu hướng lớn khung Tuần (W1) với điểm vào lệnh chi tiết khung Ngày (D1).
               - **🔍 Soi Nến Bar-by-Bar & AI Multi-Agent:** Bóc tách vi mô 18 cột cấu trúc từng cây nến hằng ngày + Tham vấn Hệ Thống 4 Trợ Lý AI Đa Tác Nhân & Bộ Não Playbook Tự Động Hóa.
            4. **🛡️ BƯỚC 4: Đi Tiền & Rủi Ro (Position Sizing & Risk Management):**
               - **🧮 Quản Trị Rủi Ro & Định Cỡ Vị Thế:** Tính toán số lượng cổ phiếu lô chẵn 100 CP theo mức chịu lỗ tối đa ($\le 1.5\%$ NAV), trần phân bổ danh mục $\le 25\%$ NAV và Bảng kế hoạch giải ngân/chốt lời 4 bước (Entry, TP1 1:2, TP2 1:3, Stop Loss).
               - **🎯 Backtest & Thống Kê Xác Suất:** Kiểm thử xác suất thắng (Win Rate %), tỷ lệ chạm TP1 (+7%), TP2 (+15%), dính SL (-5%) và tỷ lệ Realized R:R tại các mốc $T+5, T+10, T+20$.
            5. **💼 BƯỚC 5: Sổ Lệnh Thực Chiến (Portfolio Tracking & Watchlist):**
               - **💼 Sổ Lệnh & Vị Thế Thực Tế:** Ghi nhận và bám sát vị thế giao dịch thực tế, tự động tính Lãi/Lỗ theo giá EOD thời gian thực, kích hoạt đèn cảnh báo chốt lời từng phần (TP1/TP2) và cắt lỗ bảo vệ vốn.
               - **⭐ Quản Lý Danh Mục Theo Dõi (Watchlist):** Quản lý tập trung các mã tiềm năng để chuyển nhanh trạng thái soi biểu đồ.
            """
        )

    # Khởi tạo 5 Bước SOP Tác Chiến theo Hành Trình Giao Dịch Tuần Tự
    step_titles = {
        "step1": "🚦 BƯỚC 1: Thị Trường & Ngành",
        "step2": "🎯 BƯỚC 2: Tầm Soát Dẫn Sóng",
        "step3": f"🔬 BƯỚC 3: Phân Tích Đa Tầng & AI ({selected_symbol})",
        "step4": f"🛡️ BƯỚC 4: Đi Tiền & Rủi Ro ({selected_symbol})",
        "step5": "💼 BƯỚC 5: Sổ Lệnh Thực Chiến",
    }

    if mode == "🎯 BƯỚC 2: Tầm Soát Dẫn Sóng":
        step2_tab, step3_tab, step4_tab, step5_tab, step1_tab = st.tabs([
            step_titles["step2"], step_titles["step3"], step_titles["step4"], step_titles["step5"], step_titles["step1"]
        ])
    elif mode == "🔬 BƯỚC 3: Phân Tích Đa Tầng & AI":
        step3_tab, step4_tab, step5_tab, step1_tab, step2_tab = st.tabs([
            step_titles["step3"], step_titles["step4"], step_titles["step5"], step_titles["step1"], step_titles["step2"]
        ])
    elif mode == "🛡️ BƯỚC 4: Đi Tiền & Rủi Ro":
        step4_tab, step5_tab, step1_tab, step2_tab, step3_tab = st.tabs([
            step_titles["step4"], step_titles["step5"], step_titles["step1"], step_titles["step2"], step_titles["step3"]
        ])
    elif mode == "💼 BƯỚC 5: Sổ Lệnh Thực Chiến":
        step5_tab, step1_tab, step2_tab, step3_tab, step4_tab = st.tabs([
            step_titles["step5"], step_titles["step1"], step_titles["step2"], step_titles["step3"], step_titles["step4"]
        ])
    else:
        step1_tab, step2_tab, step3_tab, step4_tab, step5_tab = st.tabs([
            step_titles["step1"], step_titles["step2"], step_titles["step3"], step_titles["step4"], step_titles["step5"]
        ])

    with step1_tab:
        tab9, sub_regime = st.tabs([
            "🗺️ Bản Đồ Xoay Vòng Dòng Tiền & Ngành (RRG)",
            "🚦 Sức Khỏe Thị Trường VN-Index (Market Regime)",
        ])
        with sub_regime:
            st.markdown("### 🚦 Báo Cáo Sức Khỏe Thị Trường VN-Index (Market Regime)")

            # Header Card Đèn Giao Thông & Định Hướng Hành Động
            b_col = market_regime_info.get("badge_color", "#10B981")
            vni_c = market_regime_info.get("vni_close", 0.0)
            vni_chg = market_regime_info.get("vni_change_pct", 0.0)
            vni_cls = "badge-bull" if vni_chg >= 0 else "badge-bear"

            st.markdown(
                f"""
                <div style="background-color: {b_col}18; border: 1.5px solid {b_col}; border-radius: 10px; padding: 14px 18px; margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
                        <span style="font-size: 1.15rem; font-weight: 800; color: {b_col};">
                            {market_regime_info.get('label', 'TRẠNG THÁI THỊ TRƯỜNG')}
                        </span>
                        <span style="font-size: 0.95rem; color: #F8FAFC;">
                            VN-Index: <b>{vni_c:,.2f}</b> <span class="{vni_cls}">({vni_chg:+.2f}%)</span> | 
                            Mức độ rủi ro: <b style="color: {b_col};">{market_regime_info.get('risk_level', 'TRUNG BÌNH')}</b>
                        </span>
                    </div>
                    <div style="color: #CBD5E1; font-size: 0.88rem; margin-top: 8px; line-height: 1.45;">
                        👉 <b>Chiến Lược Tác Chiến:</b> {market_regime_info.get('action_advice', '')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown(
                r"""
                **Hệ thống giám sát vĩ mô William O'Neil & Sức khỏe thị trường:**
                - **Đếm Ngày Phân Phối (Distribution Days):** Theo dõi số phiên giảm điểm ( $\le -0.20\%$ ) kèm khối lượng lớn trong chuỗi 25 phiên gần nhất.
                - **Tỷ Lệ Độ Rộng Thị Trường (Market Breadth):** % cổ phiếu nằm trên MA20 (ngắn hạn), MA50 (trung hạn) và MA200 (dài hạn).
                - **Chiến lược phân bổ tài sản:**
                  * 🟢 **ĐÈN XANH (0–3 Ngày PP & Độ rộng $\ge 55\%$):** Thị trường thuận lợi, mở mua 80–100% tỷ trọng danh mục.
                  * 🟡 **ĐÈN VÀNG (4–5 Ngày PP hoặc Độ rộng 35%–55%):** Thị trường phân hóa, chỉ giải ngân 30–50% tỷ trọng vào các cổ phiếu có nền VCP cạn cung.
                  * 🔴 **ĐÈN ĐỎ ($\ge 6$ Ngày PP hoặc thủng MA50 hoặc Độ rộng $< 35\%$):** Áp lực bán tháo lớn, **TẠM DỪNG MUA MỚI**, ưu tiên phòng thủ tiền mặt và quản trị vị thế.
                """
            )
            c_r1, c_r2, c_r3, c_r4 = st.columns(4)
            with c_r1:
                dist_cnt = market_regime_info.get("dist_days_count", market_regime_info.get("dist_days", 0))
                st.metric("Ngày Phân Phối (25P)", f"{dist_cnt} ngày")
            with c_r2:
                ma50_pct = market_regime_info.get("pct_above_ma50", market_regime_info.get("above_ma50_pct", 0.0))
                st.metric("% CP > MA50", f"{ma50_pct:.1f}%")
            with c_r3:
                ma20_pct = market_regime_info.get("pct_above_ma20", market_regime_info.get("above_ma20_pct", 0.0))
                st.metric("% CP > MA20", f"{ma20_pct:.1f}%")
            with c_r4:
                scanned_cnt = market_regime_info.get("stocks_scanned", market_regime_info.get("total_valid", 100))
                st.metric("Mẫu Khảo Sát", f"{scanned_cnt} mã CP")

            # Bảng chi tiết các ngày phân phối
            dist_details = market_regime_info.get("dist_days_details", [])
            if dist_details:
                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                st.markdown("##### 📋 Chi Tiết Các Ngày Phân Phối Của VN-Index (Trong 25 Phiên Gần Nhất)")
                df_dist_tbl = pd.DataFrame(dist_details)
                display_dist_tbl = pd.DataFrame({
                    "Ngày Phân Phối": df_dist_tbl["date"],
                    "Cách Đây (Phiên)": df_dist_tbl["bars_ago"].apply(lambda x: f"T-{x}"),
                    "Điểm Đóng Cửa": df_dist_tbl["close"].apply(lambda x: f"{x:,.2f}"),
                    "% Giảm Điểm": df_dist_tbl["change_pct"].apply(lambda x: f"{x:+.2f}%"),
                    "Khối Lượng Khớp": df_dist_tbl["volume"].apply(lambda x: f"{x:,.0f}"),
                    "Tỷ Lệ Vol vs Phiên Trước": df_dist_tbl["vol_ratio"].apply(lambda x: f"{x:.2f}x"),
                })
                st.dataframe(display_dist_tbl, use_container_width=True, hide_index=True)
            else:
                st.info("✅ Không có ngày phân phối nào trong chuỗi 25 phiên giao dịch gần nhất.")

    with step2_tab:
        tab11, tab3, tab5, tab4, tab7, tab_confluence = st.tabs([
            "🛡️ Cổ Phiếu Đề Kháng & Radar T+5",
            "🔍 Bảng Quét Tín Hiệu VSA - VCP",
            "🚀 Cổ Phiếu Tạo Đáy Trước VN-Index",
            "🌊 NN Mua Ròng & Cầu Chủ Động Tuần",
            "📈 Cổ Phiếu Trên MA100 & MA200",
            "🧩 Tổng Hợp Hội Tụ",
        ])

    with step3_tab:
        tab1, tab2, tab10, tab_batch = st.tabs([
            f"📊 Phân Tích Đa Tầng D1 ({selected_symbol})",
            f"⏱️ Đa Khung Thời Gian W1 vs D1 ({selected_symbol})",
            f"🔍 Soi Nến Bar-by-Bar & AI Multi-Agent ({selected_symbol})",
            "⚡ Chạy Hàng Loạt Danh Mục (Batch Multi-Agent)",
        ])

    with step4_tab:
        tab_risk_sizing, tab6 = st.tabs([
            f"🧮 Quản Trị Rủi Ro & Định Cỡ Vị Thế ({selected_symbol})",
            "🎯 Backtest & Thống Kê Xác Suất",
        ])
        with tab_risk_sizing:
            st.markdown(f"### 🧮 Quản Trị Rủi Ro & Kế Hoạch Đi Tiền 4 Bước: **{selected_symbol}**")
            st.caption("Công cụ tính toán khối lượng cổ phiếu theo nguyên tắc bảo toàn vốn (lô chẵn 100 CP, rủi ro cố định ≤ 1.5% NAV) và bảng kế hoạch giải ngân/chốt lời 4 bước.")
            sdf_risk = load_stock_data(selected_symbol, data_dir=Path(data_dir_input))
            if sdf_risk is not None and not sdf_risk.empty:
                sdf_analyzed = analyze_vsa(sdf_risk)
                render_risk_management_tool(sdf_analyzed, selected_symbol, key_prefix="step4")
            else:
                st.warning(f"Không thể tải dữ liệu cổ phiếu {selected_symbol}.")

    with step5_tab:
        tab8, tab_wl_mgr = st.tabs([
            "💼 Sổ Lệnh & Vị Thế Thực Tế",
            "⭐ Quản Lý Danh Mục Theo Dõi (Watchlist)",
        ])
        with tab_wl_mgr:
            st.markdown("### ⭐ Danh Mục Theo Dõi Nhanh (Watchlist)")
            st.caption("Quản lý danh sách các mã cổ phiếu đang quan tâm để chuyển nhanh trạng thái phân tích.")
            wl_items = get_watchlist()
            if wl_items:
                st.write(f"Đang có **{len(wl_items)}** mã trong danh sách theo dõi:")
                for w_sym in wl_items:
                    wc1, wc2, wc3 = st.columns([2, 2, 6])
                    with wc1:
                        st.markdown(f"**{w_sym}**")
                    with wc2:
                        if st.button(f"🔍 Chọn {w_sym}", key=f"step5_sel_wl_{w_sym}"):
                            st.session_state["selected_symbol"] = w_sym
                            st.rerun()
                    with wc3:
                        if st.button(f"🗑️ Xóa", key=f"step5_del_wl_{w_sym}"):
                            remove_from_watchlist(w_sym)
                            st.rerun()
            else:
                st.info("Chưa có mã nào trong Watchlist. Hãy bấm nút '⭐ Thêm vào Watchlist' ở Bước 3 để lưu mã.")

    # ==========================================================================
    # TAB 1: PHÂN TÍCH ĐA TẦNG (CHI TIẾT TỪNG MÃ)
    # ==========================================================================
    with tab1:
        t1_c1, t1_c2, t1_c3, t1_c4 = st.columns([1.1, 1.3, 1.2, 1.4])
        with t1_c1:
            tab1_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab1_as_of_date",
                help="Chọn bất kỳ ngày nào trong quá khứ để xem lại (Replay) biểu đồ 4 tầng, VCP, VSA và tính toán điểm mua/cắt lỗ đúng tại ngày đó.",
            )
        with t1_c2:
            tab1_as_of_str = "" if tab1_date >= max_avail_date else tab1_date.strftime("%Y-%m-%d")
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            if tab1_as_of_str:
                st.info(f"⏳ Đang xem ngày: **{tab1_as_of_str}**")
            else:
                st.caption(f"✅ Phiên mới nhất: `{max_avail_date.strftime('%Y-%m-%d')}`")

        with t1_c3:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            current_wl = get_watchlist()
            in_wl = selected_symbol in current_wl
            if in_wl:
                if st.button("❌ Bỏ khỏi Watchlist", key="btn_remove_wl_tab1", use_container_width=True):
                    remove_from_watchlist(selected_symbol)
                    st.toast(f"Đã xóa {selected_symbol} khỏi Watchlist!")
                    st.rerun()
            else:
                if st.button("⭐ Thêm vào Watchlist", key="btn_add_wl_tab1", type="secondary", use_container_width=True):
                    add_to_watchlist(selected_symbol)
                    st.toast(f"Đã thêm {selected_symbol} vào Watchlist!")
                    st.rerun()

        with t1_c4:
            st.markdown("<div style='height: 32px;'></div>", unsafe_allow_html=True)
            st.caption(f"Mã: <b style='color:#00E5FF; font-size:1.05rem;'>{selected_symbol}</b> | Watchlist: {'⭐ Đã lưu' if in_wl else 'Chưa lưu'}", unsafe_allow_html=True)

        analysis_bundle = load_and_analyze_full(
            symbol=selected_symbol,
            data_dir_str=data_dir_input,
            benchmark_sym=benchmark_sym,
            ma_fast=int(ma_fast),
            ma_slow=int(ma_slow),
            as_of_date_str=tab1_as_of_str,
        )

        if analysis_bundle is None:
            st.warning(f"Không thể đọc dữ liệu của mã `{selected_symbol}` tại ngày `{tab1_date}`.")
        else:
            df_d1 = analysis_bundle["d1"]
            vcp_d1 = analysis_bundle["vcp_d1"]

            # Thẻ Khuyến Nghị & Phiếu Lệnh Tổng Hợp (Confluence Score & 3 Mức Giá Hành Động)
            render_recommendation_card(df_d1, vcp_d1, selected_symbol, market_regime=market_regime_info)

            render_metric_dashboard(df_d1, vcp_d1, selected_symbol)
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

            fig_multi = build_multi_layer_chart(
                df=df_d1,
                vcp_info=vcp_d1,
                symbol=selected_symbol,
                ma_fast=int(ma_fast),
                ma_slow=int(ma_slow),
                display_bars=int(display_bars),
            )
            st.plotly_chart(fig_multi, use_container_width=True)

            # Công cụ Tính toán Quy mô Lệnh & Quản trị Rủi ro (Position Sizing & R:R Planner)
            render_risk_management_tool(df_d1, selected_symbol)
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

            # 🤖 Trợ Lý Đa Tác Nhân (Multi-Agent System): Phân Tích Cung Cầu Chuyên Sâu
            render_ai_wyckoff_assistant_widget(df_d1, selected_symbol, as_of_date=tab1_as_of_str, key_prefix="tab1")
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

            # Bảng thống kê các vòng co hẹp VCP & lịch sử tín hiệu VSA gần nhất
            col_left, col_right = st.columns([1, 1.3])
            with col_left:
                st.markdown("#### 🎯 Chi Tiết Các Vòng Co Hẹp VCP (60 Phiên)")
                if vcp_d1["contractions"]:
                    waves_rows = []
                    for i, w in enumerate(vcp_d1["contractions"], start=1):
                        waves_rows.append({
                            "Vòng": f"V{i}",
                            "Ngày Đỉnh": w["high_date"].strftime("%Y-%m-%d"),
                            "Giá Đỉnh": round(w["high_price"], 2),
                            "Ngày Đáy": w["low_date"].strftime("%Y-%m-%d"),
                            "Giá Đáy": round(w["low_price"], 2),
                            "Độ Sâu (%)": f"-{w['depth_pct']:.2f}%",
                            "KL Trung Bình": f"{w['avg_volume']:,.0f}",
                            "Độ Dốc Vol": f"{w.get('vol_slope', 0.0):+.2f}",
                        })
                    st.dataframe(pd.DataFrame(waves_rows), use_container_width=True, hide_index=True)
                else:
                    st.info("Chưa ghi nhận các nhịp Swing High -> Swing Low rõ rệt trong 60 phiên gần nhất.")

            with col_right:
                st.markdown("#### 🕯️ Nhật Ký Tín Hiệu Nến VSA Gần Nhất")
                vsa_history = df_d1[df_d1["vsa_signal"] != ""].iloc[-10:].sort_values("date", ascending=False)
                if not vsa_history.empty:
                    hist_display = pd.DataFrame({
                        "Ngày": pd.to_datetime(vsa_history["date"]).dt.strftime("%Y-%m-%d"),
                        "Ký Hiệu": vsa_history["vsa_short"],
                        "Tín Hiệu VSA": vsa_history["vsa_signal"],
                        "Đóng Cửa": vsa_history["close"].round(2),
                        "Spread Ratio": vsa_history["spread_ratio"].round(2),
                        "Close Pos (%)": (vsa_history["close_pos"] * 100).round(0),
                        "Vol Ratio": vsa_history["vol_ratio"].round(2),
                        "Vol Slope 5P": vsa_history["vol_slope_5"].round(2) if "vol_slope_5" in vsa_history.columns else 0.0,
                        "Phân Kỳ CVD": vsa_history["cvd_divergence"],
                    })
                    st.dataframe(hist_display, use_container_width=True, hide_index=True)
                else:
                    st.info("Không có tín hiệu VSA đặc biệt trong các phiên gần đây.")

            # ==================================================================
            # BẢNG NHẬT KÝ CHI TIẾT 30 PHIÊN GIAO DỊCH (CHUẨN CẤU TRÚC EXCEL)
            # ==================================================================
            st.markdown("---")
            st.markdown(f"### 📑 Bảng Thông Số Định Lượng Rút Gọn & Nhật Ký Nến 30 Phiên (Fact Sheet) — <span style='color:#00E5FF;'>{selected_symbol}</span>", unsafe_allow_html=True)
            st.caption("Bảng tổng hợp chi tiết 18 trường định lượng theo chuẩn Excel: Hình học nến vi mô, khối lượng, tỷ lệ Vol/MA20, râu nến, khối ngoại mua/bán ròng, CVD Delta và diễn giải hành vi Smart Money.")

            df_excel_view = get_recent_candles_table(df_d1, num_bars=30)
            if not df_excel_view.empty:
                # 18 cột theo đúng chuẩn cấu trúc file Excel người dùng gửi
                cols_order = [
                    "Ngày", "Đóng Cửa", "% Thay Đổi", "Biên Độ (Spread)", "Tỷ Lệ Spread",
                    "Khối Lượng (CP)", "Tỷ Lệ Vol", "Vị Trí Đóng", "Râu Trên", "Râu Dưới",
                    "Ký Hiệu VSA", "Tín Hiệu VSA", "NN Mua Ròng (Tỷ)", "Cầu Chủ Động (CVD Delta)",
                    "Mansfield RS", "Cảnh Báo CVD", "Vị Thế MA", "Diễn Giải Hành Vi"
                ]
                existing_cols = [c for c in cols_order if c in df_excel_view.columns]
                display_table = df_excel_view[existing_cols].copy()

                st.dataframe(
                    display_table.style.format({
                        "Đóng Cửa": "{:,.2f}",
                        "% Thay Đổi": "{:+.2f}%",
                        "Biên Độ (Spread)": "{:,.2f}",
                        "Khối Lượng (CP)": "{:,.0f}",
                        "NN Mua Ròng (Tỷ)": "{:+.2f}",
                        "Cầu Chủ Động (CVD Delta)": "{:+,.0f}",
                        "Mansfield RS": "{:+.2f}",
                    }),
                    use_container_width=True,
                    height=450,
                    hide_index=True,
                )

                # Nút xuất dữ liệu ra file CSV và Excel
                csv_bytes = display_table.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
                st.download_button(
                    label=f"📥 Tải Bảng Dữ Liệu Excel / CSV ({selected_symbol})",
                    data=csv_bytes,
                    file_name=f"Fact_Sheet_{selected_symbol}_30P.csv",
                    mime="text/csv",
                    key="btn_download_factsheet_tab1",
                )

    # ==========================================================================
    # TAB 2: ĐA KHUNG THỜI GIAN (W1 vs D1)
    # ==========================================================================
    with tab2:
        t2_c1, t2_c2 = st.columns([1.2, 3.8])
        with t2_c1:
            tab2_date = st.date_input(
                "📅 Ngày khai thác dữ liệu (Quá khứ):",
                value=tab1_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab2_as_of_date",
                help="Chọn ngày trong quá khứ để đối chiếu cấu trúc Tuần (W1) và Ngày (D1) tại thời điểm đó.",
            )
        tab2_as_of_str = "" if tab2_date >= max_avail_date else tab2_date.strftime("%Y-%m-%d")
        analysis_bundle_w1d1 = load_and_analyze_full(
            symbol=selected_symbol,
            data_dir_str=data_dir_input,
            benchmark_sym=benchmark_sym,
            ma_fast=int(ma_fast),
            ma_slow=int(ma_slow),
            as_of_date_str=tab2_as_of_str,
        )

        if analysis_bundle_w1d1 is None:
            st.warning(f"Không có dữ liệu cho mã `{selected_symbol}` tại ngày `{tab2_date}`.")
        else:
            df_d1 = analysis_bundle_w1d1["d1"]
            df_w1 = analysis_bundle_w1d1["w1"]
            vcp_d1 = analysis_bundle_w1d1["vcp_d1"]

            wyckoff_info = classify_wyckoff_weekly_phase(df_w1)
            st.markdown(
                f"""
                <div class="metric-card" style="margin-bottom: 14px;">
                    <div class="metric-title">🧭 ĐỊNH HƯỚNG CẤU TRÚC WYCKOFF / STAGE ANALYSIS TRÊN KHUNG TUẦN (W1)</div>
                    <div class="metric-value"><span class="{wyckoff_info['color']}">{wyckoff_info['phase']}</span></div>
                    <div class="metric-sub" style="font-size:0.9rem; color:#CBD5E1;">{wyckoff_info['desc']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_w1, col_d1 = st.columns(2)
            with col_w1:
                fig_w1 = build_compact_timeframe_chart(
                    df=df_w1,
                    title=f"KHUNG TUẦN (W1) - {selected_symbol}: XU HƯỚNG CHỦ ĐẠO (MA10W & MA30W)",
                    ma1_col="ma_10w",
                    ma1_label="MA10 Tuần",
                    ma2_col="ma_30w",
                    ma2_label="MA30 Tuần",
                    bars=75,
                    is_weekly=True,
                )
                st.plotly_chart(fig_w1, use_container_width=True)

            with col_d1:
                fig_d1_compact = build_compact_timeframe_chart(
                    df=df_d1,
                    title=f"KHUNG NGÀY (D1) - {selected_symbol}: ĐIỂM VÀO LỆNH TỐI ƯU & VCP PIVOT",
                    ma1_col=f"ma_{int(ma_fast)}",
                    ma1_label=f"MA{int(ma_fast)} Ngày",
                    ma2_col=f"ma_{int(ma_slow)}",
                    ma2_label=f"MA{int(ma_slow)} Ngày",
                    bars=85,
                    is_weekly=False,
                    pivot_price=vcp_d1.get("pivot_price", np.nan),
                )
                st.plotly_chart(fig_d1_compact, use_container_width=True)

    # ==========================================================================
    # TAB 3: BẢNG QUÉT TÍN HIỆU TOÀN THỊ TRƯỜNG (SCREENER)
    # ==========================================================================
    with tab3:
        st.markdown(
            "#### 🔍 Bộ Lọc Quét Tín Hiệu VSA + VCP + Mansfield RS Toàn Thị Trường (Sắp Xếp Theo Tín Hiệu & Khối Lượng Giảm Dần)"
        )

        r1_c1, r1_c2, r1_c3, r1_c4 = st.columns([1.1, 0.9, 1.3, 1.4])
        with r1_c1:
            tab3_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab3_as_of_date",
                help="Chọn ngày trong quá khứ để lọc các cổ phiếu xuất hiện tín hiệu VSA/VCP tính đến đúng ngày đó.",
            )
            tab3_as_of_str = "" if tab3_date >= max_avail_date else tab3_date.strftime("%Y-%m-%d")
        with r1_c2:
            lookback_bars = st.selectbox(
                "Chu kỳ tín hiệu:",
                options=[1, 2, 3, 5],
                index=2,
                format_func=lambda x: f"{x} phiên gần nhất",
            )
        with r1_c3:
            signal_type_filter = st.selectbox(
                "Loại tín hiệu VSA:",
                options=[
                    "Tất cả",
                    "LPS (Sau SOS)",
                    "SOS / Breakout",
                    "Test Spring (Kiểm định)",
                    "Spring (Rũ bỏ đáy)",
                    "Test Cung",
                    "No Supply",
                    "EVR - Hấp thụ cung (Absorption)",
                    "No Demand (Tăng thiếu cầu)",
                    "EVR - Phân phối ngầm (Dumping)",
                    "Buying Climax (Mua cao trào)",
                ],
                index=0,
            )
        with r1_c4:
            breakout_filter_tab3 = st.selectbox(
                "🎯 Vị Thế / Cách Đỉnh (20P/60P/52W):",
                options=[
                    "Tất cả",
                    "🔥 Vượt Đỉnh 52 Tuần (New 52-Week High)",
                    "🚀 Vượt Đỉnh Quý (New 60-Bar High)",
                    "⚡ Vượt Đỉnh Tháng (New 20-Bar High)",
                    "Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 5%)",
                    "Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 10%)",
                    "Tiệm Cận Đỉnh Quý (Cách đỉnh <= 5%)",
                    "Tiệm Cận Đỉnh Tháng (Cách đỉnh <= 3%)",
                ],
                index=0,
                key="tab3_breakout_filter",
                help="Lọc cổ phiếu đang thiết lập đỉnh cao mới hoặc tiệm cận vùng đỉnh tháng (20P), đỉnh quý (60P), đỉnh 52 tuần (250P / ATH).",
            )

        r2_c1, r2_c2, r2_c3, r2_c4 = st.columns([1.5, 1.2, 1.1, 0.9])
        with r2_c1:
            sort_mode_label = st.selectbox(
                "Sắp xếp kết quả theo:",
                options=[
                    "Theo Tín Hiệu VSA & Khối Lượng Giảm Dần",
                    "Theo % Cách Đỉnh 52W Giảm Dần (Gần đỉnh nhất)",
                    "Theo % Cách Đỉnh Quý Giảm Dần",
                    "Theo % Cách Đỉnh Tháng Giảm Dần",
                    "Theo Khối Lượng GD (CP) Giảm Dần",
                    "Theo Đột Biến Vol Ratio (D1) Giảm Dần",
                    "Theo Điểm Hội Tụ & RS Giảm Dần",
                ],
                index=0,
            )
            sort_mode_map = {
                "Theo Tín Hiệu VSA & Khối Lượng Giảm Dần": "signal_and_vol",
                "Theo % Cách Đỉnh 52W Giảm Dần (Gần đỉnh nhất)": "dist_52w_desc",
                "Theo % Cách Đỉnh Quý Giảm Dần": "dist_60_desc",
                "Theo % Cách Đỉnh Tháng Giảm Dần": "dist_20_desc",
                "Theo Khối Lượng GD (CP) Giảm Dần": "volume_desc",
                "Theo Đột Biến Vol Ratio (D1) Giảm Dần": "vol_ratio_desc",
                "Theo Điểm Hội Tụ & RS Giảm Dần": "score_desc",
            }
            selected_sort_mode = sort_mode_map[sort_mode_label]
        with r2_c2:
            vcp_filter_mode = st.selectbox(
                "Cấu trúc VCP:",
                options=[
                    "Đạt chuẩn hoặc Đang co hẹp",
                    "Chỉ VCP Đạt chuẩn (Vol < 0.6x)",
                    "Tất cả (Không bắt buộc VCP)",
                ],
                index=2 if breakout_filter_tab3 != "Tất cả" else 0,
            )
        with r2_c3:
            min_vol_filter = st.number_input(
                "KLGD MA20 tối thiểu:",
                min_value=0,
                max_value=5_000_000,
                value=100_000,
                step=50_000,
            )
        with r2_c4:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            run_scan_btn = st.button("🚀 Quét Thị Trường", type="primary", use_container_width=True)

        req_ma100_200 = st.checkbox(
            "✅ Chỉ lấy cổ phiếu có Giá đóng cửa nằm trên cả đường MA100 và đường MA200 (Close > MA100 & Close > MA200)",
            value=False,
            key="tab3_req_ma100_200",
        )

        min_rs_filter = 0.0
        scan_key = f"{tab3_as_of_str}_{lookback_bars}_{signal_type_filter}_{breakout_filter_tab3}_{selected_sort_mode}_{vcp_filter_mode}_{min_vol_filter}_{req_ma100_200}"

        if (
            run_scan_btn
            or "screener_results" not in st.session_state
            or st.session_state.get("screener_scan_key") != scan_key
        ):
            progress_bar = st.progress(0, text="Đang khởi tạo bộ quét dữ liệu FireAnt...")

            def _update_progress(curr: int, total: int, sym: str) -> None:
                pct = min(1.0, curr / max(total, 1))
                progress_bar.progress(pct, text=f"Đang quét ({curr}/{total}): {sym}...")

            req_vcp = vcp_filter_mode != "Tất cả (Không bắt buộc VCP)"
            allow_tight = vcp_filter_mode == "Đạt chuẩn hoặc Đang co hẹp"

            kw_screen = dict(
                data_dir=Path(data_dir_input),
                lookback_signal_bars=int(lookback_bars),
                min_mansfield_rs=float(min_rs_filter),
                require_vcp=req_vcp,
                allow_vcp_tightening=allow_tight,
                min_avg_volume=float(min_vol_filter),
                sort_mode=selected_sort_mode,
                signal_filter=signal_type_filter,
                breakout_filter=breakout_filter_tab3,
                require_above_ma100_ma200=bool(req_ma100_200),
                as_of_date=tab3_as_of_str if tab3_as_of_str else None,
                progress_callback=_update_progress,
            )
            try:
                df_screen = run_market_screener(**kw_screen)
            except TypeError:
                import src.screener
                importlib.reload(src.screener)
                df_screen = src.screener.run_market_screener(**kw_screen)
            progress_bar.empty()
            st.session_state["screener_results"] = df_screen
            st.session_state["screener_scan_key"] = scan_key
            _update_leader_pool("vsa_vcp", df_screen)

        df_screen = st.session_state.get("screener_results", pd.DataFrame())
        _update_leader_pool("vsa_vcp", df_screen)

        if df_screen.empty:
            st.info(
                "Không có mã cổ phiếu nào thỏa mãn đồng thời các điều kiện lọc hiện tại. "
                "Bạn có thể nới lỏng điều kiện VCP hoặc giảm ngưỡng thanh khoản tối thiểu rồi bấm **Quét Thị Trường**."
            )
        else:
            date_note_t3 = f" tính đến ngày **`{tab3_as_of_str}`**" if tab3_as_of_str else f" tại phiên mới nhất (**`{max_avail_date.strftime('%Y-%m-%d')}`**)"
            st.success(
                f"✅ Tìm thấy **{len(df_screen)}** cổ phiếu thỏa mãn bộ tiêu chí{date_note_t3} — "
                f"Đã sắp xếp theo: **{sort_mode_label}**."
            )

            st.caption("💡 **Mẹo:** Click chọn trực tiếp một dòng trong bảng dưới đây để mở ngay Biểu đồ Đa Tầng 4 Tầng của cổ phiếu đó!")

            selection_event = st.dataframe(
                df_screen,
                use_container_width=True,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                column_config={
                    "Vị Thế Đỉnh": st.column_config.TextColumn(
                        "Vị Thế Đỉnh",
                        help="Nhận diện trực quan vị thế đỉnh của cổ phiếu.",
                    ),
                    "% Cách Đỉnh 52W": st.column_config.NumberColumn(
                        "🎯 % Cách Đỉnh 52W",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh 52 Tuần (0% là chạm/vượt đỉnh mới).",
                    ),
                    "% Cách Đỉnh Quý (60P)": st.column_config.NumberColumn(
                        "🚀 % Cách Đỉnh Quý",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh Quý 60 phiên.",
                    ),
                    "% Cách Đỉnh Tháng (20P)": st.column_config.NumberColumn(
                        "⚡ % Cách Đỉnh Tháng",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh Tháng 20 phiên.",
                    ),
                    "% Thay Đổi": st.column_config.NumberColumn("% Thay Đổi", format="%+.2f%%"),
                    "Khối Lượng GD (CP)": st.column_config.NumberColumn("Khối Lượng GD", format="%d"),
                },
            )

            # Xử lý sự kiện click chọn dòng trên bảng để xem nhanh biểu đồ
            selected_rows = []
            if selection_event and hasattr(selection_event, "selection"):
                selected_rows = selection_event.selection.get("rows", [])

            quick_sym = df_screen.iloc[selected_rows[0]]["Mã CK"] if selected_rows else df_screen.iloc[0]["Mã CK"]

            st.markdown("---")
            q_col1, q_col2 = st.columns([3, 1])
            with q_col1:
                st.markdown(f"### 📈 Xem Nhanh Biểu Đồ Đa Tầng Từ Danh Sách Lọc: `{quick_sym}`")
            with q_col2:
                if st.button(f"📌 Đưa {quick_sym} lên Sidebar chính", use_container_width=True):
                    st.session_state["selected_symbol"] = quick_sym
                    st.rerun()

            quick_bundle = load_and_analyze_full(
                symbol=quick_sym,
                data_dir_str=data_dir_input,
                benchmark_sym=benchmark_sym,
                ma_fast=int(ma_fast),
                ma_slow=int(ma_slow),
                as_of_date_str=tab3_as_of_str,
            )
            if quick_bundle is not None:
                render_metric_dashboard(quick_bundle["d1"], quick_bundle["vcp_d1"], quick_sym)
                fig_quick = build_multi_layer_chart(
                    df=quick_bundle["d1"],
                    vcp_info=quick_bundle["vcp_d1"],
                    symbol=quick_sym,
                    ma_fast=int(ma_fast),
                    ma_slow=int(ma_slow),
                    display_bars=int(display_bars),
                )
                st.plotly_chart(fig_quick, use_container_width=True, key=f"quick_chart_{quick_sym}")

    # ==========================================================================
    # TAB 4: BỘ LỌC NƯỚC NGOÀI MUA RÒNG & CẦU CHỦ ĐỘNG TRONG TUẦN (SẮP XẾP TỪ TRÊN XUỐNG DƯỚI)
    # ==========================================================================
    with tab4:
        st.markdown(
            "#### 🌊 Bộ Lọc Cổ Phiếu Nước Ngoài Mua Ròng Trong Tuần & Cầu Chủ Động (Sắp Xếp Từ Trên Xuống Dưới)"
        )

        wf_c_date, wf_c1, wf_c2, wf_c3, wf_c4, wf_c5 = st.columns([1.05, 1.1, 1.35, 1.25, 1.0, 0.9])
        with wf_c_date:
            tab4_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab4_as_of_date",
                help="Chọn ngày trong quá khứ để thống kê dòng tiền Nước ngoài & Cầu chủ động tính đến đúng ngày đó.",
            )
            tab4_as_of_str = "" if tab4_date >= max_avail_date else tab4_date.strftime("%Y-%m-%d")

        with wf_c1:
            window_label = st.selectbox(
                "Chu kỳ tính tuần:",
                options=[
                    "5 phiên gần nhất (1 Tuần)",
                    "Tuần lịch hiện tại (Thứ 2 -> Thứ 6)",
                    "10 phiên gần nhất (2 Tuần)",
                ],
                index=0,
            )
            window_map = {
                "5 phiên gần nhất (1 Tuần)": "5_sessions",
                "Tuần lịch hiện tại (Thứ 2 -> Thứ 6)": "current_week",
                "10 phiên gần nhất (2 Tuần)": "10_sessions",
            }
            window_mode_val = window_map[window_label]

        with wf_c2:
            flow_filter_label = st.selectbox(
                "Chế độ lọc dòng tiền:",
                options=[
                    "Kết hợp: NN Mua Ròng > 0 & Cầu Chủ Động > 0",
                    "Top Nước Ngoài Mua Ròng Trong Tuần (> 0)",
                    "Top Cầu Chủ Động Mạnh Nhất Tuần (> 0)",
                    "Top Nước Ngoài Bán Ròng Mạnh Nhất Tuần (< 0)",
                    "Toàn bộ cổ phiếu (Xếp từ trên xuống dưới)",
                ],
                index=0,
            )
            filter_map = {
                "Kết hợp: NN Mua Ròng > 0 & Cầu Chủ Động > 0": "both",
                "Top Nước Ngoài Mua Ròng Trong Tuần (> 0)": "foreign_only",
                "Top Cầu Chủ Động Mạnh Nhất Tuần (> 0)": "demand_only",
                "Top Nước Ngoài Bán Ròng Mạnh Nhất Tuần (< 0)": "foreign_sell_only",
                "Toàn bộ cổ phiếu (Xếp từ trên xuống dưới)": "all",
            }
            filter_mode_val = filter_map[flow_filter_label]

        with wf_c3:
            sort_by_col = st.selectbox(
                "Sắp xếp từ trên xuống dưới theo:",
                options=[
                    "NN Mua Ròng Tuần (Tỷ VNĐ)",
                    "Tín Hiệu & Khối Lượng Giảm Dần",
                    "Tổng KLGD Tuần (CP)",
                    "NN Mua Ròng Tuần (CP)",
                    "Cầu Chủ Động Ròng Tuần (CP)",
                    "GT Cầu Chủ Động Ròng (Tỷ)",
                    "Tỷ Lệ Cầu/Cung Tuần",
                    "Điểm Dòng Tiền Tuần",
                ],
                index=0,
            )

        with wf_c4:
            wf_min_vol = st.number_input(
                "KLGD MA20 tối thiểu (CP):",
                min_value=0,
                max_value=5_000_000,
                value=100_000,
                step=50_000,
                key="wf_min_vol_input",
            )

        with wf_c5:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            run_wf_btn = st.button("🔥 Lọc Dòng Tiền Tuần", type="primary", use_container_width=True)

        wf_cache_key = f"{tab4_as_of_str}_{window_mode_val}_{filter_mode_val}_{sort_by_col}_{wf_min_vol}"
        if (
            run_wf_btn
            or "weekly_flow_results" not in st.session_state
            or st.session_state.get("weekly_flow_key") != wf_cache_key
        ):
            wf_prog = st.progress(0, text="Đang quét dữ liệu Nước Ngoài & Cầu Chủ Động toàn thị trường...")

            def _wf_progress(curr: int, total: int, sym: str) -> None:
                wf_prog.progress(
                    min(1.0, curr / max(total, 1)),
                    text=f"Đang tổng hợp NN & Cầu chủ động ({curr}/{total}): {sym}...",
                )

            df_wf = run_weekly_foreign_and_demand_screener(
                data_dir=Path(data_dir_input),
                window_mode=window_mode_val,
                filter_mode=filter_mode_val,
                sort_by=sort_by_col,
                min_avg_volume=float(wf_min_vol),
                as_of_date=tab4_as_of_str if tab4_as_of_str else None,
                progress_callback=_wf_progress,
            )
            wf_prog.empty()
            st.session_state["weekly_flow_results"] = df_wf
            st.session_state["weekly_flow_key"] = wf_cache_key
            _update_leader_pool("foreign_cvd", df_wf)

        df_wf = st.session_state.get("weekly_flow_results", pd.DataFrame())
        _update_leader_pool("foreign_cvd", df_wf)

        if df_wf.empty:
            st.info(
                "Không tìm thấy cổ phiếu thỏa mãn điều kiện hiện tại. Hãy thử chuyển sang chế độ "
                "**Top Nước Ngoài Mua Ròng Trong Tuần** hoặc giảm ngưỡng KLGD tối thiểu."
            )
        else:
            # Tổng quan nhanh dòng tiền nhóm lọc được
            total_fn_bn = float(df_wf["NN Mua Ròng Tuần (Tỷ VNĐ)"].sum())
            total_demand_bn = float(df_wf["GT Cầu Chủ Động Ròng (Tỷ)"].sum())
            top1_row = df_wf.iloc[0]

            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">SỐ MÃ ĐẠT CHUẨN DÒNG TIỀN TUẦN</div>
                        <div class="metric-value"><span class="badge-info">{len(df_wf)}</span> cổ phiếu</div>
                        <div class="metric-sub">Chu kỳ: <b>{window_label}</b> ({tab4_as_of_str or max_avail_date.strftime('%Y-%m-%d')})</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with m2:
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">TOP 1 DẪN ĐẦU BẢNG XẾP HẠNG</div>
                        <div class="metric-value"><span class="badge-bull">{top1_row['Mã CK']}</span> ({top1_row['% Giá Tuần']:+.2f}%)</div>
                        <div class="metric-sub">NN: <b>{top1_row['NN Mua Ròng Tuần (Tỷ VNĐ)']:+,.2f} tỷ</b> | Cầu/Cung: <b>{top1_row['Tỷ Lệ Cầu/Cung Tuần']:.2f}x</b></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with m3:
                fn_cls = "badge-bull" if total_fn_bn >= 0 else "badge-bear"
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">TỔNG NN MUA RÒNG NHÓM LỌC</div>
                        <div class="metric-value"><span class="{fn_cls}">{total_fn_bn:+,.2f} tỷ VNĐ</span></div>
                        <div class="metric-sub">Sắp xếp giảm dần theo: <b>{sort_by_col}</b></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with m4:
                dm_cls = "badge-bull" if total_demand_bn >= 0 else "badge-bear"
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <div class="metric-title">TỔNG CẦU CHỦ ĐỘNG RÒNG (ƯỚC TÍNH)</div>
                        <div class="metric-value"><span class="{dm_cls}">{total_demand_bn:+,.2f} tỷ VNĐ</span></div>
                        <div class="metric-sub">Chênh lệch Tổng Đặt Mua − Tổng Đặt Bán</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

            # 2 Biểu đồ Top 15 từ trên xuống dưới: (1) NN Mua Ròng Tuần & (2) Cầu Chủ Động Ròng Tuần
            chart_col1, chart_col2 = st.columns(2)
            with chart_col1:
                top_fn = df_wf.sort_values("NN Mua Ròng Tuần (Tỷ VNĐ)", ascending=False).head(15).iloc[::-1]
                fig_fn_bar = go.Figure(
                    go.Bar(
                        x=top_fn["NN Mua Ròng Tuần (Tỷ VNĐ)"],
                        y=top_fn["Mã CK"],
                        orientation="h",
                        marker_color="#00E5FF",
                        text=[f"{v:+,.1f} tỷ ({d})" for v, d in zip(top_fn["NN Mua Ròng Tuần (Tỷ VNĐ)"], top_fn["Số Phiên NN Mua"])],
                        textposition="auto",
                    )
                )
                fig_fn_bar.update_layout(
                    title="🌐 TOP 15 NƯỚC NGOÀI MUA RÒNG TRONG TUẦN (TỶ VNĐ - TỪ TRÊN XUỐNG)",
                    template="plotly_dark",
                    paper_bgcolor="#0B0E14",
                    plot_bgcolor="#0F1522",
                    height=420,
                    margin=dict(l=40, r=25, t=45, b=25),
                    xaxis_title="Giá trị NN Mua Ròng Tuần (Tỷ VNĐ)",
                )
                st.plotly_chart(fig_fn_bar, use_container_width=True)

            with chart_col2:
                top_dm = df_wf.sort_values("Cầu Chủ Động Ròng Tuần (CP)", ascending=False).head(15).iloc[::-1]
                fig_dm_bar = go.Figure(
                    go.Bar(
                        x=top_dm["Cầu Chủ Động Ròng Tuần (CP)"],
                        y=top_dm["Mã CK"],
                        orientation="h",
                        marker_color="#00E676",
                        text=[
                            f"{v/1e6:+,.2f}M CP ({r:.2f}x)"
                            for v, r in zip(top_dm["Cầu Chủ Động Ròng Tuần (CP)"], top_dm["Tỷ Lệ Cầu/Cung Tuần"])
                        ],
                        textposition="auto",
                    )
                )
                fig_dm_bar.update_layout(
                    title="⚡ TOP 15 CẦU CHỦ ĐỘNG RÒNG TRONG TUẦN (DƯ MUA − DƯ BÁN - TỪ TRÊN XUỐNG)",
                    template="plotly_dark",
                    paper_bgcolor="#0B0E14",
                    plot_bgcolor="#0F1522",
                    height=420,
                    margin=dict(l=40, r=25, t=45, b=25),
                    xaxis_title="KL Cầu Chủ Động Ròng Tuần (Cổ Phiếu)",
                )
                st.plotly_chart(fig_dm_bar, use_container_width=True)

            st.markdown("#### 📋 Bảng Xếp Hạng Chi Tiết Từ Trên Xuống Dưới (Click vào dòng để xem Biểu đồ Đa Tầng)")
            wf_event = st.dataframe(
                df_wf,
                use_container_width=True,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                key="wf_dataframe_select",
            )

            wf_sel_rows = []
            if wf_event and hasattr(wf_event, "selection"):
                wf_sel_rows = wf_event.selection.get("rows", [])

            wf_quick_sym = df_wf.iloc[wf_sel_rows[0]]["Mã CK"] if wf_sel_rows else df_wf.iloc[0]["Mã CK"]

            st.markdown("---")
            w_col1, w_col2 = st.columns([3, 1])
            with w_col1:
                st.markdown(f"### 📈 Biểu Đồ Đa Tầng Chi Tiết Mã Được Chọn: `{wf_quick_sym}`")
            with w_col2:
                if st.button(f"📌 Đưa {wf_quick_sym} lên Sidebar chính", key="btn_wf_to_sidebar", use_container_width=True):
                    st.session_state["selected_symbol"] = wf_quick_sym
                    st.rerun()

            wf_bundle = load_and_analyze_full(
                symbol=wf_quick_sym,
                data_dir_str=data_dir_input,
                benchmark_sym=benchmark_sym,
                ma_fast=int(ma_fast),
                ma_slow=int(ma_slow),
                as_of_date_str=tab4_as_of_str,
            )
            if wf_bundle is not None:
                render_metric_dashboard(wf_bundle["d1"], wf_bundle["vcp_d1"], wf_quick_sym)
                fig_wf_quick = build_multi_layer_chart(
                    df=wf_bundle["d1"],
                    vcp_info=wf_bundle["vcp_d1"],
                    symbol=wf_quick_sym,
                    ma_fast=int(ma_fast),
                    ma_slow=int(ma_slow),
                    display_bars=int(display_bars),
                )
                st.plotly_chart(fig_wf_quick, use_container_width=True, key=f"wf_quick_chart_{wf_quick_sym}")

    # ==========================================================================
    # TAB 5: BỘ LỌC CỔ PHIẾU TẠO ĐÁY TRƯỚC VN-INDEX (SIÊU CỔ PHIẾU DẪN SÓNG)
    # ==========================================================================
    with tab5:
        st.subheader("🛡️ Danh Sách Cổ Phiếu Có Dòng Tiền Đỡ Giá Trước Thị Trường")
        st.caption("Nguyên lý: Khi VN-Index đang hoảng loạn tạo đáy, cổ phiếu đã dừng rơi và đi lên trước.")

        er_c_date, er_c1, er_c2, er_c3, er_c4, er_c5 = st.columns([1.05, 1.25, 0.95, 1.25, 0.95, 1.05])
        with er_c_date:
            tab5_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab5_as_of_date",
                help="Chọn ngày trong quá khứ để tìm các cổ phiếu tạo đáy trước VN-Index tại thời điểm đó.",
            )
            tab5_as_of_str = "" if tab5_date >= max_avail_date else tab5_date.strftime("%Y-%m-%d")

        with er_c1:
            lookback_window = st.slider(
                "Khung quan sát dò đáy (phiên)",
                min_value=15,
                max_value=60,
                value=30,
            )

        with er_c2:
            er_min_lead = st.selectbox(
                "Tạo đáy trước tối thiểu:",
                options=[1, 2, 3, 5, 0],
                index=0,
                format_func=lambda x: f">= {x} phiên trước VNI" if x > 0 else "Từ 0 phiên (Đồng pha trở lên)",
            )

        with er_c3:
            er_sort_by = st.selectbox(
                "Sắp xếp kết quả theo:",
                options=[
                    "Tạo đáy trước & Khối lượng giảm dần",
                    "Tín Hiệu VSA & Khối Lượng Giảm Dần",
                    "Khối Lượng GD Giảm Dần",
                    "% Tăng Từ Đáy Đến Nay Giảm Dần",
                ],
                index=0,
            )

        with er_c4:
            er_min_vol = st.number_input(
                "KLGD 10P tối thiểu (CP):",
                min_value=0,
                max_value=5_000_000,
                value=100_000,
                step=50_000,
                key="er_min_vol_input",
            )

        with er_c5:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            run_er_btn = st.button("🚀 Quét Bảng Xếp Hạng Dòng Tiền", type="primary", use_container_width=True)

        er_cache_key = f"{tab5_as_of_str}_{lookback_window}_{er_min_lead}_{er_sort_by}_{er_min_vol}"
        if (
            run_er_btn
            or "early_reversal_results" not in st.session_state
            or st.session_state.get("early_reversal_key") != er_cache_key
        ):
            with st.spinner("Đang đối soát ngày tạo đáy của toàn bộ cổ phiếu với VN-Index..."):
                er_prog = st.progress(0, text="Đang đối chiếu ngày tạo đáy từng cổ phiếu với VN-Index...")

                def _er_progress(curr: int, total: int, sym: str) -> None:
                    er_prog.progress(
                        min(1.0, curr / max(total, 1)),
                        text=f"Đang phân tích đáy sớm ({curr}/{total}): {sym}...",
                    )

                ranking_df = run_early_reversal_screener(
                    data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                    window=int(lookback_window),
                    min_lead_sessions=int(er_min_lead),
                    require_holds_bottom=True,
                    min_avg_volume=float(er_min_vol),
                    sort_by=er_sort_by,
                    as_of_date=tab5_as_of_str if tab5_as_of_str else None,
                    progress_callback=_er_progress,
                )
                er_prog.empty()
                st.session_state["early_reversal_results"] = ranking_df
                st.session_state["early_reversal_key"] = er_cache_key
                _update_leader_pool("bottom_first", ranking_df)

        ranking_df = st.session_state.get("early_reversal_results", pd.DataFrame())
        _update_leader_pool("bottom_first", ranking_df)

        if not ranking_df.empty:
            vni_b_date = ranking_df.iloc[0]["Ngày Đáy VNI"]
            super_count = int((ranking_df["Tạo đáy trước (Phiên)"] >= 3).sum())
            date_note_t5 = f" (tính đến ngày **`{tab5_as_of_str}`**)" if tab5_as_of_str else ""
            st.success(
                f"✅ Ngày đáy tham chiếu của **VN-Index** ({lookback_window} phiên{date_note_t5}): **`{vni_b_date}`** — "
                f"Phát hiện **{len(ranking_df)}** cổ phiếu tạo đáy trước và giữ vững cấu trúc tăng "
                f"(trong đó có **{super_count}** Siêu cổ phiếu tạo đáy trước `>= 3 phiên`)."
            )

            # Highlight các cổ phiếu Leader (tạo đáy trước từ 3 phiên trở lên)
            def highlight_leaders(val: Any) -> str:
                try:
                    v = float(val)
                    if v >= 3:
                        return "background-color: #065f46; color: white; font-weight: bold;"
                    elif v > 0:
                        return "background-color: #1e3a8a; color: white;"
                except (ValueError, TypeError):
                    pass
                return ""

            styler = ranking_df.style
            if hasattr(styler, "map"):
                styled_ranking = styler.map(highlight_leaders, subset=["Tạo đáy trước (Phiên)"])
            else:
                styled_ranking = styler.applymap(highlight_leaders, subset=["Tạo đáy trước (Phiên)"])

            er_event = st.dataframe(
                styled_ranking,
                use_container_width=True,
                height=500,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                key="er_dataframe_select",
            )

            er_sel_rows = []
            if er_event and hasattr(er_event, "selection"):
                er_sel_rows = er_event.selection.get("rows", [])

            er_quick_sym = ranking_df.iloc[er_sel_rows[0]]["Mã CP"] if er_sel_rows else ranking_df.iloc[0]["Mã CP"]

            st.markdown("---")
            e_col1, e_col2 = st.columns([3, 1])
            with e_col1:
                st.markdown(f"### 📈 Biểu Đồ Đa Tầng Cổ Phiếu Tạo Đáy Trước VN-Index: `{er_quick_sym}`")
            with e_col2:
                if st.button(f"📌 Đưa {er_quick_sym} lên Sidebar chính", key="btn_er_to_sidebar", use_container_width=True):
                    st.session_state["selected_symbol"] = er_quick_sym
                    st.rerun()

            er_bundle = load_and_analyze_full(
                symbol=er_quick_sym,
                data_dir_str=data_dir_input,
                benchmark_sym=benchmark_sym,
                ma_fast=int(ma_fast),
                ma_slow=int(ma_slow),
                as_of_date_str=tab5_as_of_str,
            )
            if er_bundle is not None:
                render_metric_dashboard(er_bundle["d1"], er_bundle["vcp_d1"], er_quick_sym)
                fig_er_quick = build_multi_layer_chart(
                    df=er_bundle["d1"],
                    vcp_info=er_bundle["vcp_d1"],
                    symbol=er_quick_sym,
                    ma_fast=int(ma_fast),
                    ma_slow=int(ma_slow),
                    display_bars=int(display_bars),
                )
                st.plotly_chart(fig_er_quick, use_container_width=True, key=f"er_quick_chart_{er_quick_sym}")
        else:
            st.warning("Không tìm thấy dữ liệu phù hợp hoặc chưa có file VNINDEX.")

    # ==========================================================================
    # TAB 6: BACKTEST & THỐNG KÊ XÁC SUẤT (WIN RATE, TP1/TP2/SL, REALIZED R:R)
    # ==========================================================================
    with tab6:
        st.subheader("🎯 Backtesting & Thống Kê Xác Suất Định Lượng (T+5 • T+10 • T+20)")
        st.caption(
            "Kiểm thử lịch sử các điểm mua chuẩn Wyckoff/Minervini ('LPS (Sau SOS)', 'VCP Breakout' kèm điều kiện Mansfield RS > 0) "
            "để đo lường xác suất chạm TP1, TP2, dính SL và tỷ lệ Risk:Reward thực tế."
        )

        bt_r1c1, bt_r1c2, bt_r1c3, bt_r1c4, bt_r1c5 = st.columns([1.3, 1.5, 0.95, 0.95, 0.9])
        with bt_r1c1:
            bt_scope = st.selectbox(
                "Phạm vi dữ liệu Backtest:",
                options=[
                    f"Cổ phiếu đang chọn ({selected_symbol} - Toàn bộ lịch sử)",
                    "Danh mục Thị trường (100 mã thanh khoản cao)",
                    "Danh mục Thị trường (250 mã thanh khoản cao)",
                ],
                index=0,
            )

        with bt_r1c2:
            bt_signals = st.multiselect(
                "Tín hiệu kích hoạt giải ngân (Entry Signals):",
                options=[
                    "LPS (Sau SOS)",
                    "VCP Breakout",
                    "SOS / Breakout",
                    "Test Cung",
                    "No Supply",
                ],
                default=["LPS (Sau SOS)", "VCP Breakout"],
            )

        with bt_r1c3:
            bt_start_date = st.date_input(
                "📅 Lọc từ ngày (Quá khứ):",
                value=min_avail_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="bt_filter_start_date",
                help="Giới hạn ngày bắt đầu để thống kê các lệnh Backtest trong quá khứ.",
            )

        with bt_r1c4:
            bt_end_date = st.date_input(
                "📅 Đến ngày (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="bt_filter_end_date",
                help="Giới hạn ngày kết thúc để xem kết quả thống kê xác suất tính đến thời điểm lịch sử mong muốn.",
            )

        with bt_r1c5:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            bt_require_rs = st.checkbox(
                "Bắt buộc RS > 0",
                value=True,
                help="Chỉ mở vị thế mua khi cổ phiếu có sức mạnh tương đối Mansfield RS > 0 (mạnh hơn VN-Index).",
            )

        bt_r2c1, bt_r2c2, bt_r2c3, bt_r2c4 = st.columns([1.0, 1.0, 1.0, 1.1])
        with bt_r2c1:
            bt_sl_pct = st.number_input(
                "Ngưỡng Cắt Lỗ - Stop Loss (%):",
                min_value=1.0,
                max_value=25.0,
                value=5.0,
                step=0.5,
            )
        with bt_r2c2:
            bt_tp1_pct = st.number_input(
                "Mục tiêu Chốt Lời 1 - TP1 (%):",
                min_value=2.0,
                max_value=50.0,
                value=7.0,
                step=0.5,
            )
        with bt_r2c3:
            bt_tp2_pct = st.number_input(
                "Mục tiêu Chốt Lời 2 - TP2 (%):",
                min_value=5.0,
                max_value=100.0,
                value=15.0,
                step=1.0,
            )
        with bt_r2c4:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            run_bt_btn = st.button("⚡ Chạy Backtest & Thống Kê Xác Suất", type="primary", use_container_width=True)

        if not bt_signals:
            st.warning("Vui lòng chọn ít nhất 1 tín hiệu kích hoạt giải ngân (ví dụ: `LPS (Sau SOS)` hoặc `VCP Breakout`).")
        else:
            horizons_list = (5, 10, 20)
            bt_cache_key = (
                f"{bt_scope}_{'_'.join(sorted(bt_signals))}_{bt_require_rs}_"
                f"{bt_sl_pct}_{bt_tp1_pct}_{bt_tp2_pct}_{selected_symbol}"
            )

            if (
                run_bt_btn
                or "bt_trades_df" not in st.session_state
                or st.session_state.get("bt_cache_key") != bt_cache_key
            ):
                with st.spinner("Đang quét lịch sử tín hiệu và mô phỏng đường đi giá tại T+5, T+10, T+20..."):
                    if bt_scope.startswith("Cổ phiếu đang chọn"):
                        # Tải lịch sử dài (tối đa 1200 phiên ~ 5 năm) cho mã đang chọn
                        df_full_hist = load_stock_data(
                            selected_symbol,
                            data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                            max_bars=1200,
                            include_orderflow=True,
                        )
                        bench_hist = load_benchmark_data(
                            data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                            preferred_symbol=benchmark_sym,
                        )
                        bt_trades = backtest_single_symbol(
                            df=df_full_hist,
                            target_signals=bt_signals,
                            stop_loss_pct=float(bt_sl_pct),
                            take_profit_1=float(bt_tp1_pct),
                            take_profit_2=float(bt_tp2_pct),
                            horizons=horizons_list,
                            symbol=selected_symbol,
                            require_rs_positive=bool(bt_require_rs),
                            benchmark_df=bench_hist,
                            data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                        )
                    else:
                        max_syms = 100 if "100" in bt_scope else 250
                        bt_prog = st.progress(0, text="Đang chạy Backtest danh mục thị trường...")

                        def _bt_progress(curr: int, total: int, sym: str) -> None:
                            bt_prog.progress(
                                min(1.0, curr / max(total, 1)),
                                text=f"Đang Backtest lịch sử ({curr}/{total}): {sym}...",
                            )

                        bt_trades = run_portfolio_backtest(
                            data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                            target_signals=bt_signals,
                            stop_loss_pct=float(bt_sl_pct),
                            take_profit_1=float(bt_tp1_pct),
                            take_profit_2=float(bt_tp2_pct),
                            horizons=horizons_list,
                            require_rs_positive=bool(bt_require_rs),
                            min_avg_volume=150_000.0,
                            max_bars_per_symbol=350,
                            max_symbols=max_syms,
                            progress_callback=_bt_progress,
                        )
                        bt_prog.empty()

                    st.session_state["bt_trades_df"] = bt_trades
                    st.session_state["bt_cache_key"] = bt_cache_key

            bt_trades = st.session_state.get("bt_trades_df", pd.DataFrame())

            # Áp dụng bộ lọc khoảng ngày quá khứ (Từ ngày -> Đến ngày)
            if bt_trades is not None and not bt_trades.empty and "Ngày Tín Hiệu" in bt_trades.columns:
                sig_dates = pd.to_datetime(bt_trades["Ngày Tín Hiệu"]).dt.date
                bt_trades = bt_trades[(sig_dates >= bt_start_date) & (sig_dates <= bt_end_date)].reset_index(drop=True)

            if bt_trades is None or bt_trades.empty:
                st.info(
                    "Không tìm thấy lệnh lịch sử nào thỏa mãn tổ hợp tín hiệu trong khoảng thời gian đã chọn. "
                    "Bạn có thể mở rộng khoảng ngày `Từ ngày -> Đến ngày`, tắt bớt điều kiện `RS > 0` hoặc chọn `Danh mục Thị trường (100 mã thanh khoản cao)`."
                )
            else:
                bt_stats = aggregate_backtest_metrics(bt_trades, horizons=horizons_list)

                st.markdown("#### 📊 Thẻ Thống Kê Xác Suất Win Rate & Realized Risk:Reward Theo Chu Kỳ Nắm Giữ")
                h_cols = st.columns(3)
                for idx_h, h_val in enumerate(horizons_list):
                    stat = bt_stats.get(h_val, {})
                    wr = stat.get("win_rate_pct", 0.0)
                    rr = stat.get("realized_rr", 0.0)
                    tp1_r = stat.get("tp1_hit_rate_pct", 0.0)
                    tp2_r = stat.get("tp2_hit_rate_pct", 0.0)
                    sl_r = stat.get("sl_hit_rate_pct", 0.0)
                    avg_ret = stat.get("avg_realized_return_pct", 0.0)
                    avg_hold = stat.get("avg_hold_return_pct", 0.0)
                    avg_w = stat.get("avg_win_pct", 0.0)
                    avg_l = stat.get("avg_loss_pct", 0.0)
                    exp_pct = stat.get("expectancy_pct", 0.0)
                    pf = stat.get("profit_factor", 0.0)
                    n_tr = stat.get("total_trades", 0)
                    n_w = stat.get("win_trades", 0)
                    n_l = stat.get("loss_trades", 0)

                    wr_color = "#00E676" if wr >= 55 else ("#FFB300" if wr >= 45 else "#FF5252")
                    rr_color = "#00E5FF" if rr >= 1.5 else ("#FFD740" if rr >= 1.0 else "#FF8A80")
                    ret_color = "#00E676" if avg_ret > 0 else "#FF5252"

                    with h_cols[idx_h]:
                        st.markdown(
                            f"""
                            <div class="metric-card">
                                <div class="metric-title">⏱️ KHUNG NẮM GIỮ T+{h_val} ({n_tr} LỆNH)</div>
                                <div class="metric-value" style="color:{wr_color};">
                                    Win Rate: {wr:.1f}%
                                    <span style="font-size:0.88rem; color:#94A3B8; font-weight:500;">({n_w}W / {n_l}L)</span>
                                </div>
                                <div style="margin-top:6px; font-size:0.95rem; font-weight:600; color:{rr_color};">
                                    ⚖️ Realized R:R = {rr:.2f}x
                                    <span style="font-size:0.8rem; color:#CBD5E1; font-weight:400;">
                                        (Win TB: +{avg_w:.2f}% | Loss TB: {avg_l:.2f}%)
                                    </span>
                                </div>
                                <hr style="border-color:#1E293B; margin:8px 0;">
                                <div class="metric-sub" style="line-height:1.55;">
                                    • 🎯 Chạm <b>TP1 (+{bt_tp1_pct:.1f}%)</b>: <b style="color:#00E676;">{tp1_r:.1f}%</b><br>
                                    • 🚀 Chạm <b>TP2 (+{bt_tp2_pct:.1f}%)</b>: <b style="color:#00B0FF;">{tp2_r:.1f}%</b><br>
                                    • 🛡️ Dính <b>SL (-{bt_sl_pct:.1f}%)</b>: <b style="color:#FF5252;">{sl_r:.1f}%</b><br>
                                    • 💰 Lợi nhuận TB (Có QT Rủi ro): <b style="color:{ret_color};">{avg_ret:+.2f}%</b><br>
                                    • 📈 Lợi nhuận giữ thuần T+{h_val}: <b>{avg_hold:+.2f}%</b><br>
                                    • 🧮 Kỳ vọng (Expectancy): <b>{exp_pct:+.2f}%/lệnh</b> | PF: <b>{pf:.2f}</b>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)

                # Bảng tổng hợp so sánh ngang giữa T+5, T+10, T+20
                summary_rows = []
                for h_val in horizons_list:
                    s = bt_stats.get(h_val, {})
                    summary_rows.append({
                        "Chu Kỳ": f"T+{h_val}",
                        "Tổng Số Lệnh": s.get("total_trades", 0),
                        "Win Rate (%)": s.get("win_rate_pct", 0.0),
                        f"Xác Suất Đạt TP1 (+{bt_tp1_pct:.1f}%)": s.get("tp1_hit_rate_pct", 0.0),
                        f"Xác Suất Đạt TP2 (+{bt_tp2_pct:.1f}%)": s.get("tp2_hit_rate_pct", 0.0),
                        f"Xác Suất Dính SL (-{bt_sl_pct:.1f}%)": s.get("sl_hit_rate_pct", 0.0),
                        "Lợi Nhuận Thực Tế TB (%)": s.get("avg_realized_return_pct", 0.0),
                        "Lợi Nhuận Giữ Thuần TB (%)": s.get("avg_hold_return_pct", 0.0),
                        "MFE Đỉnh TB (%)": s.get("avg_mfe_pct", 0.0),
                        "MAE Đáy TB (%)": s.get("avg_mae_pct", 0.0),
                        "Avg Win (%)": s.get("avg_win_pct", 0.0),
                        "Avg Loss (%)": s.get("avg_loss_pct", 0.0),
                        "Realized R:R": s.get("realized_rr", 0.0),
                        "Profit Factor": s.get("profit_factor", 0.0),
                    })
                st.markdown("#### 📋 Bảng Tổng Hợp So Sánh Xác Suất Giữa T+5, T+10 Và T+20")
                st.dataframe(pd.DataFrame(summary_rows), use_container_width=True, hide_index=True)

                # Bảng chi tiết từng lệnh trong quá khứ
                st.markdown("#### 📜 Nhật Ký Chi Tiết Từng Lệnh Trong Quá Khứ (Click chọn dòng để xem Biểu đồ Đa tầng)")
                display_cols = [
                    "Mã CK",
                    "Ngày Tín Hiệu",
                    "Tín Hiệu",
                    "Giá Mua (Entry)",
                    "Giá SL",
                    "Giá TP1",
                    "Giá TP2",
                    "Mansfield RS",
                    "Vol Ratio",
                    "ret_realized_T5",
                    "outcome_T5",
                    "ret_realized_T10",
                    "outcome_T10",
                    "ret_realized_T20",
                    "outcome_T20",
                ]
                existing_cols = [c for c in display_cols if c in bt_trades.columns]
                trade_log_df = bt_trades[existing_cols].rename(
                    columns={
                        "ret_realized_T5": "Lãi/Lỗ T+5 (%)",
                        "outcome_T5": "Kết Quả T+5",
                        "ret_realized_T10": "Lãi/Lỗ T+10 (%)",
                        "outcome_T10": "Kết Quả T+10",
                        "ret_realized_T20": "Lãi/Lỗ T+20 (%)",
                        "outcome_T20": "Kết Quả T+20",
                    }
                )

                def _style_trade_return(val: Any) -> str:
                    try:
                        v = float(val)
                        if v >= float(bt_tp1_pct):
                            return "background-color: #065f46; color: white; font-weight: bold;"
                        elif v > 0:
                            return "color: #00E676; font-weight: 600;"
                        elif v <= -float(bt_sl_pct):
                            return "background-color: #7f1d1d; color: white; font-weight: bold;"
                        elif v < 0:
                            return "color: #FF5252;"
                    except (ValueError, TypeError):
                        pass
                    return ""

                ret_subset = [
                    c for c in ("Lãi/Lỗ T+5 (%)", "Lãi/Lỗ T+10 (%)", "Lãi/Lỗ T+20 (%)")
                    if c in trade_log_df.columns
                ]
                bt_styler = trade_log_df.style
                if hasattr(bt_styler, "map"):
                    styled_trades = bt_styler.map(_style_trade_return, subset=ret_subset)
                else:
                    styled_trades = bt_styler.applymap(_style_trade_return, subset=ret_subset)

                bt_event = st.dataframe(
                    styled_trades,
                    use_container_width=True,
                    height=460,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    key="bt_trade_log_select",
                )

                bt_sel_rows = []
                if bt_event and hasattr(bt_event, "selection"):
                    bt_sel_rows = bt_event.selection.get("rows", [])

                bt_inspect_sym = (
                    str(trade_log_df.iloc[bt_sel_rows[0]]["Mã CK"])
                    if bt_sel_rows
                    else str(trade_log_df.iloc[0]["Mã CK"])
                )

                if bt_inspect_sym in ordered_symbols:
                    st.markdown("---")
                    bt_c1, bt_c2 = st.columns([3, 1])
                    with bt_c1:
                        st.markdown(f"### 📈 Biểu Đồ Đa Tầng Kiểm Chứng Lịch Sử Giao Dịch: `{bt_inspect_sym}`")
                    with bt_c2:
                        if st.button(
                            f"📌 Đưa {bt_inspect_sym} lên Sidebar chính",
                            key="btn_bt_to_sidebar",
                            use_container_width=True,
                        ):
                            st.session_state["selected_symbol"] = bt_inspect_sym
                            st.rerun()

                    bt_bundle = load_and_analyze_full(
                        symbol=bt_inspect_sym,
                        data_dir_str=data_dir_input,
                        benchmark_sym=benchmark_sym,
                        ma_fast=int(ma_fast),
                        ma_slow=int(ma_slow),
                    )
                    if bt_bundle is not None:
                        fig_bt_quick = build_multi_layer_chart(
                            df=bt_bundle["d1"],
                            vcp_info=bt_bundle["vcp_d1"],
                            symbol=bt_inspect_sym,
                            ma_fast=int(ma_fast),
                            ma_slow=int(ma_slow),
                            display_bars=int(display_bars),
                        )
                        st.plotly_chart(fig_bt_quick, use_container_width=True, key=f"bt_quick_chart_{bt_inspect_sym}")

    # ==========================================================================
    # TAB 7: BỘ LỌC CỔ PHIẾU CÓ GIÁ ĐÓNG CỬA TRÊN ĐƯỜNG MA100 & ĐƯỜNG MA200
    # ==========================================================================
    with tab7:
        st.subheader("📈 Danh Sách Cổ Phiếu Có Giá Đóng Cửa Trên Đường MA100 & Đường MA200")
        st.caption(
            "Lọc các cổ phiếu đang giữ vững xu hướng tăng trung và dài hạn (Close > MA100 & Close > MA200), "
            "sắp xếp theo độ ưu tiên Tín hiệu VSA (LPS -> SOS -> Test Cung -> No Supply) và Khối lượng giảm dần."
        )

        ma_c_date, ma_c1, ma_c_bo = st.columns([1.1, 1.45, 1.45])
        with ma_c_date:
            tab7_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab7_as_of_date",
                help="Chọn bất kỳ ngày nào trong quá khứ để lọc các cổ phiếu đóng cửa trên đường MA100 & MA200 tại đúng ngày đó.",
            )
            tab7_as_of_str = "" if tab7_date >= max_avail_date else tab7_date.strftime("%Y-%m-%d")

        with ma_c1:
            ma_cond_label = st.selectbox(
                "Điều kiện xu hướng MA100 & MA200:",
                options=[
                    "Giá đóng cửa > MA100 & > MA200 (Tất cả)",
                    "Uptrend chuẩn: Giá > MA50 > MA100 > MA200",
                    "Vừa bứt phá vượt lên trên MA100/MA200 (1-5 phiên)",
                ],
                index=0,
            )
            ma_cond_map = {
                "Giá đóng cửa > MA100 & > MA200 (Tất cả)": "both",
                "Uptrend chuẩn: Giá > MA50 > MA100 > MA200": "stage2_alignment",
                "Vừa bứt phá vượt lên trên MA100/MA200 (1-5 phiên)": "fresh_breakout",
            }
            ma_cond_val = ma_cond_map[ma_cond_label]

        with ma_c_bo:
            ma_breakout_filter = st.selectbox(
                "🎯 Vị Thế Vượt Đỉnh:",
                options=[
                    "Tất cả",
                    "🔥 Vượt Đỉnh 52 Tuần (New 52-Week High)",
                    "🚀 Vượt Đỉnh Quý (New 60-Bar High)",
                    "⚡ Vượt Đỉnh Tháng (New 20-Bar High)",
                    "Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 5%)",
                    "Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 10%)",
                    "Tiệm Cận Đỉnh Quý (Cách đỉnh <= 5%)",
                    "Tiệm Cận Đỉnh Tháng (Cách đỉnh <= 3%)",
                ],
                index=0,
                key="ma_breakout_filter_sel",
                help="Lọc cổ phiếu đang thiết lập Đỉnh cao mới 52 tuần (All-Time High / 1-Year High), Đỉnh Quý 60 phiên, Đỉnh Tháng 20 phiên hoặc tiệm cận đỉnh.",
            )

        ma_c2, ma_c3, ma_c4, ma_c5 = st.columns([1.2, 1.2, 0.9, 0.9])
        with ma_c2:
            ma_vsa_filter = st.selectbox(
                "Kết hợp Tín hiệu VSA (1-3P):",
                options=[
                    "Tất cả",
                    "Chỉ mã có Tín hiệu Mua VSA (1-3P)",
                    "LPS (Sau SOS)",
                    "SOS / Breakout",
                    "Test Spring (Kiểm định)",
                    "Spring (Rũ bỏ đáy)",
                    "Test Cung",
                    "No Supply",
                    "EVR - Hấp thụ cung (Absorption)",
                    "Buying Climax (Mua cao trào)",
                    "Upthrust / Climax",
                    "No Demand (Tăng thiếu cầu)",
                    "EVR - Phân phối ngầm (Dumping)",
                ],
                index=0,
            )

        with ma_c3:
            ma_sort_by = st.selectbox(
                "Sắp xếp kết quả theo:",
                options=[
                    "Tín Hiệu VSA & Khối Lượng Giảm Dần",
                    "% Cách Đỉnh 52W Giảm Dần",
                    "% Cách Đỉnh Quý Giảm Dần",
                    "% Cách Đỉnh Tháng Giảm Dần",
                    "Khối Lượng GD Giảm Dần",
                    "% Trên MA200 Giảm Dần",
                    "Mansfield RS Giảm Dần",
                ],
                index=0,
            )

        with ma_c4:
            ma_min_vol = st.number_input(
                "KLGD MA20 tối thiểu (CP):",
                min_value=0,
                max_value=5_000_000,
                value=100_000,
                step=50_000,
                key="ma_min_vol_input",
            )

        with ma_c5:
            st.markdown("<div style='height: 26px;'></div>", unsafe_allow_html=True)
            run_ma_btn = st.button("🚀 Quét Cổ Phiếu Trên MA100/200", type="primary", use_container_width=True)

        ma_req_rs = st.checkbox(
            "Chỉ lấy cổ phiếu có Sức mạnh tương đối Mansfield RS > 0 (Khỏe hơn VN-Index)",
            value=False,
            key="ma_req_rs_chk",
        )

        ma_cache_key = f"v4_{tab7_as_of_str}_{ma_cond_val}_{ma_breakout_filter}_{ma_vsa_filter}_{ma_sort_by}_{ma_min_vol}_{ma_req_rs}"
        if (
            run_ma_btn
            or "ma100_200_results" not in st.session_state
            or st.session_state.get("ma100_200_key") != ma_cache_key
        ):
            with st.spinner("Đang quét toàn thị trường tìm cổ phiếu đóng cửa trên đường MA100 & MA200..."):
                ma_prog = st.progress(0, text="Đang tính toán MA100, MA200 & Tín hiệu VSA...")

                def _ma_progress(curr: int, total: int, sym: str) -> None:
                    ma_prog.progress(
                        min(1.0, curr / max(total, 1)),
                        text=f"Đang quét MA100/MA200 ({curr}/{total}): {sym}...",
                    )

                df_ma_res = run_ma100_ma200_screener(
                    data_dir=Path(data_dir_input) if data_dir_input else DATA_DIR,
                    filter_condition=ma_cond_val,
                    require_rs_positive=bool(ma_req_rs),
                    vsa_filter=ma_vsa_filter,
                    breakout_filter=ma_breakout_filter,
                    min_avg_volume=float(ma_min_vol),
                    sort_by=ma_sort_by,
                    as_of_date=tab7_as_of_str if tab7_as_of_str else None,
                    progress_callback=_ma_progress,
                )
                ma_prog.empty()
                st.session_state["ma100_200_results"] = df_ma_res
                st.session_state["ma100_200_key"] = ma_cache_key
                _update_leader_pool("above_ma100_200", df_ma_res)

        df_ma_res = st.session_state.get("ma100_200_results", pd.DataFrame())
        _update_leader_pool("above_ma100_200", df_ma_res)

        if df_ma_res.empty:
            st.info("Không tìm thấy cổ phiếu nào thỏa mãn điều kiện trên MA100 & MA200 với bộ lọc hiện tại.")
        else:
            vsa_active_cnt = int((df_ma_res["Tín Hiệu VSA (1-3P)"] != "—").sum())
            uptrend_cnt = int(df_ma_res["Cấu Trúc Xu Hướng MA"].str.contains("Uptrend Chuẩn").sum())
            date_note_t7 = f" tính đến ngày **`{tab7_as_of_str}`**" if tab7_as_of_str else f" tại phiên mới nhất (**`{max_avail_date.strftime('%Y-%m-%d')}`**)"
            st.success(
                f"✅ Tìm thấy **{len(df_ma_res)}** cổ phiếu có **Giá đóng cửa nằm trên cả đường MA100 và MA200**{date_note_t7} "
                f"(trong đó có **{uptrend_cnt}** mã đạt cấu trúc `Giá > MA50 > MA100 > MA200` và **{vsa_active_cnt}** mã vừa phát tín hiệu VSA)."
            )

            ma_event = st.dataframe(
                df_ma_res,
                use_container_width=True,
                height=500,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                column_config={
                    "Vị Thế Đỉnh": st.column_config.TextColumn(
                        "Vị Thế Đỉnh",
                        help="Nhận diện trực quan vị thế đỉnh của cổ phiếu.",
                    ),
                    "% Cách Đỉnh 52W": st.column_config.NumberColumn(
                        "🎯 % Cách Đỉnh 52W",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh 52 Tuần (0% là chạm/vượt đỉnh mới).",
                    ),
                    "% Cách Đỉnh Quý (60P)": st.column_config.NumberColumn(
                        "🚀 % Cách Đỉnh Quý",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh Quý 60 phiên.",
                    ),
                    "% Cách Đỉnh Tháng (20P)": st.column_config.NumberColumn(
                        "⚡ % Cách Đỉnh Tháng",
                        format="%+.2f%%",
                        help="Khoảng cách % so với Đỉnh Tháng 20 phiên.",
                    ),
                    "% Thay Đổi": st.column_config.NumberColumn("% Thay Đổi", format="%+.2f%%"),
                    "% Trên MA100": st.column_config.NumberColumn("% Trên MA100", format="%+.2f%%"),
                    "% Trên MA200": st.column_config.NumberColumn("% Trên MA200", format="%+.2f%%"),
                    "Khối Lượng GD (CP)": st.column_config.NumberColumn("Khối Lượng GD", format="%d"),
                },
                key="ma100_200_df_select",
            )

            ma_sel_rows = []
            if ma_event and hasattr(ma_event, "selection"):
                ma_sel_rows = ma_event.selection.get("rows", [])

            ma_quick_sym = df_ma_res.iloc[ma_sel_rows[0]]["Mã CK"] if ma_sel_rows else df_ma_res.iloc[0]["Mã CK"]

            st.markdown("---")
            m_col1, m_col2 = st.columns([3, 1])
            with m_col1:
                st.markdown(f"### 📈 Biểu Đồ Đa Tầng Cổ Phiếu Trên MA100 & MA200: `{ma_quick_sym}`")
            with m_col2:
                if st.button(f"📌 Đưa {ma_quick_sym} lên Sidebar chính", key="btn_ma_to_sidebar", use_container_width=True):
                    st.session_state["selected_symbol"] = ma_quick_sym
                    st.rerun()

            ma_bundle = load_and_analyze_full(
                symbol=ma_quick_sym,
                data_dir_str=data_dir_input,
                benchmark_sym=benchmark_sym,
                ma_fast=int(ma_fast),
                ma_slow=int(ma_slow),
                as_of_date_str=tab7_as_of_str,
            )
            if ma_bundle is not None:
                render_metric_dashboard(ma_bundle["d1"], ma_bundle["vcp_d1"], ma_quick_sym)
                fig_ma_quick = build_multi_layer_chart(
                    df=ma_bundle["d1"],
                    vcp_info=ma_bundle["vcp_d1"],
                    symbol=ma_quick_sym,
                    ma_fast=int(ma_fast),
                    ma_slow=int(ma_slow),
                    display_bars=int(display_bars),
                )
                st.plotly_chart(fig_ma_quick, use_container_width=True, key=f"ma_quick_chart_{ma_quick_sym}")

    # ==========================================================================
    # TAB 8: SỔ LỆNH & QUẢN LÝ VỊ THẾ THỰC TẾ (PORTFOLIO TRACKER & PAPER TRADING)
    # ==========================================================================
    with tab8:
        st.subheader("💼 Sổ Giao Dịch & Quản Lý Vị Thế Thực Tế (Portfolio Tracker)")
        st.caption(
            "Theo dõi danh mục vị thế đang mở (OPEN), tự động cập nhật Lãi/Lỗ theo giá FireAnt mới nhất, "
            "cảnh báo chạm ngưỡng Chốt Lời (TP1 / TP2) hoặc Cắt Lỗ (Stop Loss), và lưu lại lịch sử lệnh đã đóng."
        )

        if "portfolio_saved_msg" in st.session_state and st.session_state["portfolio_saved_msg"]:
            st.success(st.session_state.pop("portfolio_saved_msg"))

        pnl_summary = update_portfolio_pnl(data_dir=Path(data_dir_input), as_of_date=global_as_of_str)

        # 4 Thẻ Metric Tổng Quan Danh Mục
        p_c1, p_c2, p_c3, p_c4 = st.columns(4)
        pnl_val_vnd = pnl_summary["total_pnl_val"]
        pnl_pct_val = pnl_summary["total_pnl_pct"]
        pnl_badge_col = "#10B981" if pnl_val_vnd >= 0 else "#EF4444"

        with p_c1:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">1. TỔNG VỐN ĐẦU TƯ GỐC</div>
                    <div class="metric-value" style="color:#F8FAFC;">{pnl_summary['total_cost']:,.0f} đ</div>
                    <div class="metric-sub">Số vị thế đang mở: <b>{len(pnl_summary['positions'])} mã</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with p_c2:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">2. TỔNG GIÁ TRỊ THỊ TRƯỜNG</div>
                    <div class="metric-value" style="color:#00E5FF;">{pnl_summary['total_market_val']:,.0f} đ</div>
                    <div class="metric-sub">Theo giá đóng cửa FireAnt mới nhất</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with p_c3:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">3. TỔNG LÃI / LỖ (PNL)</div>
                    <div class="metric-value" style="color:{pnl_badge_col};">{pnl_val_vnd:+,.0f} đ</div>
                    <div class="metric-sub">Tỷ suất sinh lời: <b style="color:{pnl_badge_col};">{pnl_pct_val:+.2f}%</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with p_c4:
            st.markdown(
                f"""
                <div class="metric-card">
                    <div class="metric-title">4. PHÂN BỔ LÃI / LỖ</div>
                    <div class="metric-value">
                        <span style="color:#10B981;">{pnl_summary['win_positions']} Lãi</span> / 
                        <span style="color:#EF4444;">{pnl_summary['loss_positions']} Lỗ</span>
                    </div>
                    <div class="metric-sub">Tỷ lệ thắng hiện tại: <b>{(pnl_summary['win_positions']/max(len(pnl_summary['positions']),1))*100:.0f}%</b></div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Hiển thị các thông báo cảnh báo TP / SL nếu có
        if pnl_summary["alerts"]:
            st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
            for alert in pnl_summary["alerts"]:
                if alert["type"] == "STOP_LOSS":
                    st.error(alert["message"])
                elif alert["type"] == "TAKE_PROFIT_2":
                    st.success(alert["message"])
                else:
                    st.warning(alert["message"])

        st.markdown("---")

        # Bảng danh sách vị thế đang mở (OPEN)
        st.markdown("### 📋 Danh Sách Vị Thế Đang Nắm Giữ (OPEN POSITIONS)")
        open_df = pnl_summary["positions"]
        if open_df.empty:
            st.info("Hiện chưa có vị thế nào trong danh mục. Hãy sang **Tab 1** -> mở công cụ **Position Sizing** và nhấn **`📝 Lưu vị thế này vào Sổ Giao Dịch`** để bắt đầu!")
        else:
            display_cols = [
                "id", "Mã CK", "Ngày Mua", "Giá Vốn", "Khối Lượng", "Giá Hiện Tại",
                "Stop Loss", "TP1 (1:2)", "TP2 (1:3)", "Lãi / Lỗ (VNĐ)", "Lãi / Lỗ (%)",
                "Cảnh Báo Hành Động", "Ghi Chú"
            ]
            st.dataframe(
                open_df[display_cols].style.format({
                    "Giá Vốn": "{:,.2f}",
                    "Khối Lượng": "{:,.0f}",
                    "Giá Hiện Tại": "{:,.2f}",
                    "Stop Loss": "{:,.2f}",
                    "TP1 (1:2)": "{:,.2f}",
                    "TP2 (1:3)": "{:,.2f}",
                    "Lãi / Lỗ (VNĐ)": "{:+,.0f}",
                    "Lãi / Lỗ (%)": "{:+.2f}%",
                }),
                use_container_width=True,
                hide_index=True,
            )

            # Thao tác Đóng vị thế hoặc Xóa vị thế
            st.markdown("#### ⚡ Thao Tác Nhanh Trên Vị Thế:")
            pos_act_c1, pos_act_c2, pos_act_c3, pos_act_c4 = st.columns([1.5, 1.2, 1.5, 1.2])
            with pos_act_c1:
                selected_pos_id = st.selectbox(
                    "Chọn mã vị thế cần xử lý:",
                    options=open_df["id"].tolist(),
                    format_func=lambda x: f"{open_df[open_df['id']==x]['Mã CK'].iloc[0]} ({x}) - Mua: {open_df[open_df['id']==x]['Giá Vốn'].iloc[0]:,.2f}",
                    key="tab8_select_pos",
                )
            target_row = open_df[open_df["id"] == selected_pos_id].iloc[0]
            with pos_act_c2:
                close_price_input = st.number_input(
                    "Giá đóng vị thế:",
                    value=float(target_row["Giá Hiện Tại"]),
                    step=0.1,
                    key="tab8_close_price_input",
                )
            with pos_act_c3:
                close_note_input = st.text_input(
                    "Lý do / Ghi chú đóng:",
                    value="Chốt lời theo kỷ luật" if target_row["Lãi / Lỗ (%)"] > 0 else "Cắt lỗ vi phạm",
                    key="tab8_close_note",
                )
            with pos_act_c4:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                btn_close = st.button("🔴 Đóng Vị Thế", type="primary", use_container_width=True, key="tab8_btn_close")
                if btn_close:
                    res_c = close_position(
                        pos_id=selected_pos_id,
                        close_price=close_price_input,
                        notes=close_note_input,
                    )
                    if res_c["success"]:
                        st.success(res_c["message"])
                        st.rerun()
                    else:
                        st.error(res_c["message"])

        # Bảng Lịch sử các vị thế đã đóng (CLOSED POSITIONS)
        st.markdown("---")
        with st.expander("📜 Lịch Sử Các Vị Thế Đã Đóng (Closed Trades Archive)", expanded=False):
            all_df = get_all_positions()
            closed_df = all_df[all_df["status"] == "CLOSED"].copy()
            if closed_df.empty:
                st.caption("Chưa có vị thế nào được đóng.")
            else:
                closed_df["pnl_vnd"] = (closed_df["close_price"] - closed_df["entry_price"]) * closed_df["shares"] * 1000.0
                closed_df["pnl_pct"] = ((closed_df["close_price"] - closed_df["entry_price"]) / closed_df["entry_price"].replace(0, 1e-4)) * 100.0

                archive_cols = ["id", "symbol", "entry_date", "entry_price", "shares", "close_date", "close_price", "pnl_vnd", "pnl_pct", "notes"]
                st.dataframe(
                    closed_df[archive_cols].rename(columns={
                        "symbol": "Mã CK",
                        "entry_date": "Ngày Mua",
                        "entry_price": "Giá Mua",
                        "shares": "Khối Lượng",
                        "close_date": "Ngày Bán",
                        "close_price": "Giá Bán",
                        "pnl_vnd": "Lãi / Lỗ (VNĐ)",
                        "pnl_pct": "Lãi / Lỗ (%)",
                        "notes": "Ghi Chú",
                    }).style.format({
                        "Giá Mua": "{:,.2f}",
                        "Khối Lượng": "{:,.0f}",
                        "Giá Bán": "{:,.2f}",
                        "Lãi / Lỗ (VNĐ)": "{:+,.0f}",
                        "Lãi / Lỗ (%)": "{:+.2f}%",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )

    # ==========================================================================
    # TAB 9: XOAY VÒNG DÒNG TIỀN THEO NHÓM NGÀNH (SECTOR ROTATION & RRG)
    # ==========================================================================
    with tab9:
        st.subheader("🗺️ Bản Đồ Xoay Vòng Dòng Tiền Theo Nhóm Ngành (Sector Rotation & RRG)")
        st.caption(
            "Phân tích sức mạnh dòng tiền của 13 nhóm ngành trụ cột theo mô hình **Relative Rotation Graph (RRG)**. "
            "Giúp nhà đầu tư phát hiện dòng tiền thông minh (Smart Money) đang chảy vào ngành nào để tập trung giải ngân."
        )

        s9_c_date, s9_c_info = st.columns([1.2, 3.8])
        with s9_c_date:
            tab9_date = st.date_input(
                "📅 Ngày khai thác (Quá khứ):",
                value=global_selected_date,
                min_value=min_avail_date,
                max_value=max_avail_date,
                key="tab9_as_of_date",
                help="Chọn bất kỳ ngày nào trong quá khứ để xem bản đồ luân chuyển dòng tiền ngành tại đúng ngày đó.",
            )
            tab9_as_of_str = "" if tab9_date >= max_avail_date else tab9_date.strftime("%Y-%m-%d")

        with st.spinner("⏳ Đang tính toán sức mạnh và độ rộng dòng tiền 13 nhóm ngành..."):
            sec_df = calculate_sector_breadth_and_rs(
                data_dir=Path(data_dir_input),
                benchmark_symbol="VNINDEX",
                as_of_date=tab9_as_of_str,
                lookback_bars=120,
            )

        if sec_df.empty:
            st.warning("Không thể tính toán dữ liệu xoay vòng ngành tại thời điểm này.")
        else:
            # 4 Thẻ Đếm Ngành theo 4 Pha RRG
            leading_cnt = int((sec_df["Pha RRG"] == "Dẫn Dắt (Leading)").sum())
            improving_cnt = int((sec_df["Pha RRG"] == "Cải Thiện (Improving)").sum())
            weakening_cnt = int((sec_df["Pha RRG"] == "Suy Yếu (Weakening)").sum())
            lagging_cnt = int((sec_df["Pha RRG"] == "Tụt Hậu (Lagging)").sum())

            r_c1, r_c2, r_c3, r_c4 = st.columns(4)
            with r_c1:
                st.markdown(
                    f"""
                    <div class="metric-card" style="border-left: 4px solid #10B981;">
                        <div class="metric-title">🟢 DẪN DẮT (LEADING)</div>
                        <div class="metric-value" style="color:#10B981;">{leading_cnt} Ngành</div>
                        <div class="metric-sub">RS > 0 & Momentum > 0</div>
                        <div class="metric-sub" style="color:#A7F3D0;">👉 Ưu tiên giải ngân 70% vốn</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with r_c2:
                st.markdown(
                    f"""
                    <div class="metric-card" style="border-left: 4px solid #0284C7;">
                        <div class="metric-title">🔵 CẢI THIỆN (IMPROVING)</div>
                        <div class="metric-value" style="color:#38BDF8;">{improving_cnt} Ngành</div>
                        <div class="metric-sub">RS <= 0 & Momentum > 0</div>
                        <div class="metric-sub" style="color:#BAE6FD;">👉 Canh mua sớm tại nền</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with r_c3:
                st.markdown(
                    f"""
                    <div class="metric-card" style="border-left: 4px solid #F59E0B;">
                        <div class="metric-title">🟡 SUY YẾU (WEAKENING)</div>
                        <div class="metric-value" style="color:#F59E0B;">{weakening_cnt} Ngành</div>
                        <div class="metric-sub">RS > 0 & Momentum <= 0</div>
                        <div class="metric-sub" style="color:#FDE68A;">👉 Không mua đuổi, canh chốt</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with r_c4:
                st.markdown(
                    f"""
                    <div class="metric-card" style="border-left: 4px solid #EF4444;">
                        <div class="metric-title">🔴 TỤT HẬU (LAGGING)</div>
                        <div class="metric-value" style="color:#EF4444;">{lagging_cnt} Ngành</div>
                        <div class="metric-sub">RS <= 0 & Momentum <= 0</div>
                        <div class="metric-sub" style="color:#FECACA;">👉 Tạm tránh xa, không bắt đáy</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)

            # Biểu đồ Scatter 4 Góc Phần Tư RRG (Relative Rotation Graph) bằng Plotly
            st.markdown("#### 🧭 Ma Trận Xoay Vòng RRG (RS-Ratio vs RS-Momentum)")
            fig_rrg = go.Figure()

            # Vẽ 4 góc phần tư bằng hình chữ nhật mờ
            x_min = min(float(sec_df["RS-Ratio (%)"].min()) - 2.0, -8.0)
            x_max = max(float(sec_df["RS-Ratio (%)"].max()) + 2.0, 8.0)
            y_min = min(float(sec_df["RS-Momentum"].min()) - 2.0, -5.0)
            y_max = max(float(sec_df["RS-Momentum"].max()) + 2.0, 8.0)

            # Góc 1: Leading (Xanh lá)
            fig_rrg.add_shape(type="rect", x0=0, y0=0, x1=x_max, y1=y_max, fillcolor="rgba(16, 185, 129, 0.08)", line_width=0, layer="below")
            # Góc 2: Weakening (Vàng cam)
            fig_rrg.add_shape(type="rect", x0=0, y0=y_min, x1=x_max, y1=0, fillcolor="rgba(245, 158, 11, 0.08)", line_width=0, layer="below")
            # Góc 3: Lagging (Đỏ)
            fig_rrg.add_shape(type="rect", x0=x_min, y0=y_min, x1=0, y1=0, fillcolor="rgba(239, 68, 68, 0.08)", line_width=0, layer="below")
            # Góc 4: Improving (Xanh lam)
            fig_rrg.add_shape(type="rect", x0=x_min, y0=0, x1=0, y1=y_max, fillcolor="rgba(2, 132, 199, 0.08)", line_width=0, layer="below")

            # Đường trục tọa độ 0, 0
            fig_rrg.add_hline(y=0.0, line_color="#64748B", line_width=1.5, line_dash="dash")
            fig_rrg.add_vline(x=0.0, line_color="#64748B", line_width=1.5, line_dash="dash")

            # Vẽ các điểm Scatter cho từng ngành
            for _, r in sec_df.iterrows():
                fig_rrg.add_trace(go.Scatter(
                    x=[r["RS-Ratio (%)"]],
                    y=[r["RS-Momentum"]],
                    mode="markers+text",
                    name=r["Nhóm Ngành"],
                    text=[f"<b>{r['Nhóm Ngành']}</b>"],
                    textposition="top center",
                    textfont=dict(size=11, color="#F8FAFC"),
                    marker=dict(
                        size=14,
                        color=r["Mã Màu"],
                        line=dict(color="#FFFFFF", width=1.5),
                    ),
                    hovertemplate=(
                        f"<b>{r['Nhóm Ngành']}</b><br>"
                        f"Pha: {r['Pha RRG']}<br>"
                        f"RS-Ratio: %{{x:.2f}}%<br>"
                        f"RS-Momentum: %{{y:.2f}}<br>"
                        f"% Trên MA50: {r['% Trên MA50']}%<br>"
                        f"<extra></extra>"
                    ),
                ))

            # Chú thích 4 góc phần tư trên biểu đồ
            fig_rrg.add_annotation(x=x_max*0.7, y=y_max*0.85, text="<b>🟢 DẪN DẮT (LEADING)</b>", showarrow=False, font=dict(color="#10B981", size=13))
            fig_rrg.add_annotation(x=x_min*0.7, y=y_max*0.85, text="<b>🔵 CẢI THIỆN (IMPROVING)</b>", showarrow=False, font=dict(color="#38BDF8", size=13))
            fig_rrg.add_annotation(x=x_max*0.7, y=y_min*0.85, text="<b>🟡 SUY YẾU (WEAKENING)</b>", showarrow=False, font=dict(color="#F59E0B", size=13))
            fig_rrg.add_annotation(x=x_min*0.7, y=y_min*0.85, text="<b>🔴 TỤT HẬU (LAGGING)</b>", showarrow=False, font=dict(color="#EF4444", size=13))

            fig_rrg.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0B0E14",
                plot_bgcolor="#0F172A",
                height=520,
                margin=dict(l=40, r=40, t=30, b=40),
                xaxis=dict(title="<b>Sức Mạnh Tương Đối (RS-Ratio %) so với VN-Index</b>", zeroline=False),
                yaxis=dict(title="<b>Đà Tăng Tốc Dòng Tiền (RS-Momentum)</b>", zeroline=False),
                showlegend=False,
            )
            st.plotly_chart(fig_rrg, use_container_width=True)

            st.markdown("---")

            # Bảng Xếp Hạng Chi Tiết Dòng Tiền Các Ngành
            st.markdown("### 📊 Bảng Xếp Hạng & Khuyến Nghị Tác Chiến Theo Nhóm Ngành")
            display_sec_cols = [
                "Nhóm Ngành", "Trạng Thái RRG", "RS-Ratio (%)", "RS-Momentum",
                "% Trên MA50", "% Trên MA20", "Số Mã Quét", "Các Mã Tiêu Biểu", "Khuyến Nghị Tác Chiến"
            ]

            sec_event = st.dataframe(
                sec_df[display_sec_cols],
                use_container_width=True,
                height=420,
                hide_index=True,
                on_select="rerun",
                selection_mode="single-row",
                key="sector_df_select",
            )

            # Cho phép click chọn 1 ngành để xem ngay Top cổ phiếu mạnh nhất trong ngành đó
            sec_sel_rows = []
            if sec_event and hasattr(sec_event, "selection"):
                sec_sel_rows = sec_event.selection.get("rows", [])

            chosen_sector = sec_df.iloc[sec_sel_rows[0]]["Nhóm Ngành"] if sec_sel_rows else sec_df.iloc[0]["Nhóm Ngành"]

            st.markdown("---")
            # ==================================================================
            # 1. BẢNG DANH MỤC TOP CỔ PHIẾU DẪN ĐẦU CÁC NGÀNH MẠNH
            # ==================================================================
            st.markdown("### 🏆 Bảng Xếp Hạng Siêu Cổ Phiếu Dẫn Đầu Các Nhóm Ngành Mạnh (Leaders Across Sectors)")
            st.caption(r"Quét toàn bộ cổ phiếu từ các nhóm ngành đang ở pha **🟢 Dẫn Dắt (Leading)** & **🔵 Cải Thiện (Improving)**, lọc thanh khoản $\ge 150.000$ CP/phiên và xếp hạng từ mạnh nhất đến yếu nhất theo **Mansfield RS**.")

            with st.spinner("⏳ Đang tầm soát các siêu cổ phiếu dẫn đầu ngành..."):
                leaders_across_df = get_top_leaders_across_leading_sectors(
                    data_dir=Path(data_dir_input),
                    as_of_date=tab9_as_of_str,
                    top_n_sectors=3,
                    top_n_stocks_per_sector=4,
                    min_avg_vol=150_000,
                )

            if not leaders_across_df.empty:
                st.dataframe(
                    leaders_across_df.style.format({
                        "Giá Hiện Tại": "{:,.2f}",
                        "% Biến Động": "{:+.2f}%",
                        "Khối Lượng": "{:,.0f}",
                        "Tỷ Lệ Vol (Vol/MA20)": "{:.2f}x",
                        "Mansfield RS": "{:+.2f}",
                        "Close Pos": "{:.2f}",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )

                st.markdown("#### ⚡ Chọn Nhanh Siêu Cổ Phiếu Dẫn Sóng Toàn Thị Trường:")
                chips_cols = st.columns(min(6, len(leaders_across_df)))
                for idx, row in leaders_across_df.head(6).iterrows():
                    sym_lead = row["Mã CK"]
                    with chips_cols[idx]:
                        if st.button(
                            f"🔍 Soi {sym_lead} ({row['Mansfield RS']:+.1f})",
                            key=f"btn_chip_lead_{sym_lead}",
                            use_container_width=True,
                        ):
                            st.session_state["selected_symbol"] = sym_lead
                            st.rerun()

            st.markdown("---")
            st.markdown(f"### 🎯 Top Cổ Phiếu Theo Nhóm Ngành Cụ Thể: <span style='color:#00E5FF;'>{chosen_sector}</span>", unsafe_allow_html=True)
            st.caption(f"Danh sách các cổ phiếu thuộc nhóm ngành **{chosen_sector}**, sắp xếp theo Sức mạnh Mansfield RS giảm dần và tín hiệu VSA.")

            sec_stocks_df = get_sector_top_stocks(chosen_sector, data_dir=Path(data_dir_input), as_of_date=tab9_as_of_str)

            if not sec_stocks_df.empty:
                st.dataframe(
                    sec_stocks_df.style.format({
                        "Giá Hiện Tại": "{:,.2f}",
                        "% Thay Đổi": "{:+.2f}%",
                        "Khối Lượng": "{:,.0f}",
                        "Mansfield RS": "{:+.2f}",
                        "Close Pos": "{:.2f}",
                        "Vol Ratio": "{:.2f}x",
                    }),
                    use_container_width=True,
                    hide_index=True,
                )

                st.markdown("#### ⚡ Chọn Nhanh Cổ Phiếu Trong Ngành Để Xem Biểu Đồ Đa Tầng:")
                pick_cols = st.columns(min(6, len(sec_stocks_df)))
                for idx, row in sec_stocks_df.head(6).iterrows():
                    sym_c = row["Mã CK"]
                    col_idx = pick_cols[idx]
                    with col_idx:
                        if st.button(f"🔍 Soi {sym_c} ({row['Mansfield RS']:+.1f})", key=f"btn_pick_sec_stock_{sym_c}", use_container_width=True):
                            st.session_state["selected_symbol"] = sym_c
                            st.rerun()

            # ==================================================================
            # 2. KHU VỰC TẦM SOÁT & TRÍCH XUẤT FACT SHEET NHANH
            # ==================================================================
            st.markdown("---")
            cur_inspect_sym = st.session_state.get("selected_symbol", "FPT")
            # Tìm nhóm ngành của mã hiện tại
            cur_inspect_sector = "Chung Thị Trường"
            for sec_k, sec_v in SECTOR_MAPPING.items():
                if cur_inspect_sym in sec_v:
                    cur_inspect_sector = sec_k
                    break

            with st.container():
                st.markdown(
                    f"""
                    <div style="background-color: #111827; border: 1px solid #1E293B; border-left: 5px solid #00E5FF; border-radius: 8px; padding: 14px 18px; margin-bottom: 15px;">
                        <span style="color: #00E5FF; font-weight: 700; font-size: 1.15rem;">🛡️ TẦM SOÁT NHANH CỔ PHIẾU: {cur_inspect_sym}</span>
                        <span style="color: #94A3B8; font-size: 0.95rem; margin-left: 12px;">(Nhóm Ngành: <b>{cur_inspect_sector}</b>)</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # Nạp nhanh dữ liệu phân tích Fact Sheet cho cur_inspect_sym
                raw_fact_df = load_stock_data(cur_inspect_sym, data_dir=Path(data_dir_input), max_bars=100, include_orderflow=True)
                if raw_fact_df is not None and not raw_fact_df.empty and len(raw_fact_df) >= 20:
                    cutoff_fact_ts = pd.to_datetime(tab9_as_of_str) if tab9_as_of_str else None
                    if cutoff_fact_ts is not None:
                        raw_fact_df = raw_fact_df[pd.to_datetime(raw_fact_df["date"]) <= cutoff_fact_ts]

                    bm_fact_df = load_benchmark_data(Path(data_dir_input), "VNINDEX")
                    if bm_fact_df is not None and cutoff_fact_ts is not None:
                        bm_fact_df = bm_fact_df[pd.to_datetime(bm_fact_df["date"]) <= cutoff_fact_ts]

                    df_fact_rs = calculate_mansfield_rs(raw_fact_df, bm_fact_df, sma_period=50)
                    df_fact_vsa = analyze_vsa(df_fact_rs)
                    df_fact_of = analyze_orderflow(df_fact_vsa)
                    of_summary = get_latest_orderflow_summary(df_fact_of)

                    last_bar = df_fact_of.iloc[-1]
                    fact_c_now = float(last_bar["close"])
                    fact_rs = float(last_bar.get("mansfield_rs", 0.0))
                    fact_vol_ratio = float(last_bar.get("vol_ratio", 1.0))
                    fact_close_pos = float(last_bar.get("close_pos", 0.5))

                    # Tín hiệu VSA 3 phiên gần nhất
                    recent_sigs = df_fact_of.tail(3)
                    sig_found = recent_sigs[recent_sigs["vsa_signal"] != ""]
                    fact_vsa_label = str(sig_found.iloc[-1]["vsa_signal"]) if not sig_found.empty else "Tích lũy bình thường"

                    # Vị thế đáy (Higher Low)
                    f_lows = df_fact_of["low"].values
                    f_low_rec = np.min(f_lows[-10:]) if len(f_lows) >= 10 else f_lows[-1]
                    f_low_prev = np.min(f_lows[-25:-10]) if len(f_lows) >= 25 else f_low_rec

                    # Đối chiếu Phân kỳ Đáy với VN-Index
                    vni_hl_div = False
                    try:
                        if vni_raw is not None and not vni_raw.empty and len(vni_raw) >= 20:
                            v_lows = vni_raw["low"].values
                            v_rec = np.min(v_lows[-10:])
                            v_prev = np.min(v_lows[-25:-10])
                            if f_low_rec >= f_low_prev * 0.99 and v_rec < v_prev * 0.995:
                                vni_hl_div = True
                    except Exception:
                        vni_hl_div = False

                    if vni_hl_div:
                        fact_hl_status = "🌟 Đáy 2 Cao Hơn VNI (Higher Low)"
                    elif f_low_rec > f_low_prev * 1.01:
                        fact_hl_status = "Đáy Sau Cao Hơn (Higher Low)"
                    elif f_low_rec >= f_low_prev * 0.98:
                        fact_hl_status = "Giữ Nền Đáy Bằng (Double Bottom)"
                    else:
                        fact_hl_status = "Thủng Đáy Gần (Lower Low)"

                    # Xếp hạng RS trong ngành
                    sec_syms = SECTOR_MAPPING.get(cur_inspect_sector, [])
                    sec_rank_str = f"Mã thuộc ngành {cur_inspect_sector}"
                    if not sec_stocks_df.empty and "Mã CK" in sec_stocks_df.columns:
                        match_sym = sec_stocks_df[sec_stocks_df["Mã CK"] == cur_inspect_sym]
                        if not match_sym.empty:
                            rank_val = match_sym.index[0] + 1
                            sec_rank_str = f"Top {rank_val}/{len(sec_stocks_df)} trong ngành"

                    # 4 Thẻ Metric Tốc Hành
                    m1, m2, m3, m4 = st.columns(4)
                    with m1:
                        st.markdown(
                            f"""
                            <div class="metric-card" style="border-left: 4px solid #00E5FF;">
                                <div class="metric-title">1. SỨC MẠNH MANSFIELD RS</div>
                                <div class="metric-value" style="color: {'#10B981' if fact_rs > 0 else '#EF4444'};">{fact_rs:+.2f}</div>
                                <div class="metric-sub" style="color:#00E5FF;">{sec_rank_str}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with m2:
                        st.markdown(
                            f"""
                            <div class="metric-card" style="border-left: 4px solid #F59E0B;">
                                <div class="metric-title">2. HÀNH ĐỘNG VSA (3P)</div>
                                <div class="metric-value" style="font-size: 1.15rem; color:#FBBF24;">{fact_vsa_label}</div>
                                <div class="metric-sub">Vol Ratio: <b>{fact_vol_ratio:.2f}x</b> | Close Pos: <b>{fact_close_pos:.0%}</b></div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with m3:
                        st.markdown(
                            f"""
                            <div class="metric-card" style="border-left: 4px solid #10B981;">
                                <div class="metric-title">3. TRẠNG THÁI KHÁNG THỊ TRƯỜNG</div>
                                <div class="metric-value" style="font-size: 1.05rem; color:#34D399;">{fact_hl_status}</div>
                                <div class="metric-sub">Giá hiện tại: <b>{fact_c_now:,.2f}</b></div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with m4:
                        delta_v = of_summary.get("volume_delta", 0.0)
                        f_net = of_summary.get("foreign_net", 0.0)
                        st.markdown(
                            f"""
                            <div class="metric-card" style="border-left: 4px solid #8B5CF6;">
                                <div class="metric-title">4. DÒNG TIỀN ĐẶT LỆNH & KHỐI NGOẠI</div>
                                <div class="metric-value" style="font-size: 1.1rem; color: {'#10B981' if delta_v > 0 else '#EF4444'};">ΔV: {delta_v:+,.0f}</div>
                                <div class="metric-sub">NN Ròng: <b>{f_net:+,.0f} CP</b> | {of_summary.get('cvd_divergence', 'Đồng thuận')}</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    # Định Hướng Hành Động Tác Chiến Tức Thì
                    if fact_rs > 0 and "Higher Low" in fact_hl_status and fact_vol_ratio >= 1.0:
                        action_rec_text = "🚀 **ĐẠT CHUẨN DẪN SÓNG (LEADER):** Cổ phiếu có sức mạnh RS vượt trội so với thị trường chung, cấu trúc đáy sau cao hơn và dòng tiền chủ động hấp thụ tốt. Ưu tiên giải ngân khi có nhịp Test Cung / LPS quanh hỗ trợ."
                        callout_border = "#10B981"
                        callout_bg = "rgba(16, 185, 129, 0.08)"
                    elif "Upthrust" in fact_vsa_label or fact_close_pos < 0.35:
                        action_rec_text = "⚠️ **XUẤT HIỆN ÁP LỰC CHẶN BÁN (UPTHRUST / LOWER CLOSE):** Cổ phiếu bị bán dội ngược cuối phiên hoặc thân nến râu trên dài. Tạm dừng mua đuổi, kiên nhẫn quan sát nhịp rũ bỏ kiểm định nền giá."
                        callout_border = "#EF4444"
                        callout_bg = "rgba(239, 68, 68, 0.08)"
                    else:
                        action_rec_text = "⏳ **ĐANG THỬ LỬA & TÍCH LŨY KIỂM ĐỊNH NỀN:** Cổ phiếu vận động trong biên độ tích lũy an toàn, thanh khoản kiểm soát tốt. Theo dõi chặt chẽ phiên bùng nổ SOS hoặc thêm vào Radar để nhận diện bứt phá sớm."
                        callout_border = "#F59E0B"
                        callout_bg = "rgba(245, 158, 11, 0.08)"

                    st.markdown(
                        f"""
                        <div style="background-color: {callout_bg}; border-left: 4px solid {callout_border}; border-radius: 6px; padding: 12px 16px; margin: 12px 0;">
                            <span style="color: #F8FAFC; font-size: 0.95rem;">{action_rec_text}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # Bộ đôi Nút Tác Chiến 1-Click
                    act_c1, act_c2 = st.columns(2)
                    with act_c1:
                        if st.button(
                            f"🚀 Chuyển Thẳng Sang BƯỚC 3 (Soi Biểu Đồ Đa Tầng & AI: {cur_inspect_sym})",
                            type="primary",
                            use_container_width=True,
                            key="btn_goto_step3_from_sec",
                        ):
                            st.session_state["pending_sop_mode"] = "🔬 BƯỚC 3: Phân Tích Đa Tầng & AI"
                            st.session_state["selected_symbol"] = cur_inspect_sym
                            st.rerun()

                    with act_c2:
                        curr_anchor_date = tab9_as_of_str if tab9_as_of_str else None
                        if st.button(
                            f"⭐ Thêm {cur_inspect_sym} Vào Radar Thử Lửa (BƯỚC 2)",
                            use_container_width=True,
                            key="btn_add_radar_from_sec",
                        ):
                            res = add_to_resilient_watchlist(
                                symbol=cur_inspect_sym,
                                anchor_date=curr_anchor_date,
                                entry_ref_price=fact_c_now,
                                notes=f"Từ Sub-tab Xoay Vòng Ngành ({cur_inspect_sector}) | RS {fact_rs:+.1f}",
                                data_dir=Path(data_dir_input),
                            )
                            if isinstance(res, dict) and res.get("success"):
                                st.success(f"✅ Đã thêm {cur_inspect_sym} vào Radar Thử Lửa T+5 thành công!")
                                st.toast(f"Đã lưu {cur_inspect_sym} vào Radar Thử Lửa thành công!", icon="⭐")
                                st.rerun()
                            elif res:
                                st.success(f"✅ Đã thêm {cur_inspect_sym} vào Radar Thử Lửa T+5 thành công!")
                                st.rerun()
                            else:
                                st.error("Không thể lưu vào Radar. Vui lòng kiểm tra lại file data/resilient_watchlist.json.")

    with tab10:
        st.markdown(f"## 🔍 Đọc Nến Hằng Ngày & Soi Hành Động Giá (Bar-by-Bar Reader) - <span style='color:#00E5FF;'>{selected_symbol}</span>", unsafe_allow_html=True)
        st.caption("Bóc tách cấu trúc vi mô của từng cây nến, đo lường tương quan Nỗ lực (Khối lượng) vs Kết quả (Biên độ giá) theo VSA Tom Williams & Richard Wyckoff.")

        # Widget Trạng Thái Bộ Não Playbook (Inherited Knowledge)
        render_playbook_status_widget(key_prefix="tab10_header")

        bundle_tab10 = load_and_analyze_full(
            symbol=selected_symbol,
            data_dir_str=data_dir_input,
            benchmark_sym=benchmark_sym,
            ma_fast=int(ma_fast),
            ma_slow=int(ma_slow),
            as_of_date_str="",
        )

        if bundle_tab10 is None or "d1" not in bundle_tab10 or bundle_tab10["d1"].empty:
            st.warning(f"Không thể tải dữ liệu nến chi tiết cho mã `{selected_symbol}`. Vui lòng kiểm tra lại mã hoặc thư mục dữ liệu.")
        else:
            df_bar_d1 = bundle_tab10["d1"].copy()
            recent_candles_df = get_recent_candles_table(df_bar_d1, num_bars=30)

            if recent_candles_df.empty:
                st.warning("Chưa có đủ số phiên giao dịch để phân tích nến hằng ngày.")
            else:
                date_options = recent_candles_df["Ngày"].tolist()

                st.markdown("---")
                sel_c1, sel_c2 = st.columns([2.5, 1.5])
                with sel_c1:
                    chosen_date = st.selectbox(
                        "📅 Chọn phiên giao dịch cần soi chi tiết (Mặc định: Phiên mới nhất):",
                        options=date_options,
                        index=0,
                        key="tab10_bar_date_select",
                    )
                with sel_c2:
                    st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                    st.caption(f"⚡ Mã cổ phiếu: **{selected_symbol}** | Khung thời gian: **Ngày (D1)** | Tổng số phiên: **{len(df_bar_d1)}**")

                # Tìm target_idx từ chosen_date
                chosen_row = recent_candles_df[recent_candles_df["Ngày"] == chosen_date]
                target_idx = int(chosen_row["_idx"].iloc[0]) if not chosen_row.empty else -1

                candle_data = analyze_single_candle(df_bar_d1, target_idx=target_idx, symbol=selected_symbol)

                # =============================================================
                # PHẦN 1: BẢNG ĐIỀU KHIỂN GIẢI MÃ CÂY NẾN (SELECTED CANDLE DECODER)
                # =============================================================
                st.markdown(f"### 🎯 Bảng Giải Mã Cây Nến Phiên Ngày: <span style='color:#00E5FF;'>{candle_data['date']}</span>", unsafe_allow_html=True)

                pct_color = "#10B981" if candle_data["pct_change"] >= 0 else "#EF4444"
                pct_sign = "+" if candle_data["pct_change"] > 0 else ""

                m_c1, m_c2, m_c3, m_c4 = st.columns(4)
                with m_c1:
                    st.markdown(
                        f"""<div class="metric-card" style="border-left: 4px solid {candle_data['candle_color']};">
<div class="metric-title">1. GIÁ ĐÓNG CỬA & BIẾN ĐỘNG</div>
<div class="metric-value" style="color:#F8FAFC;">
{candle_data['close']:,.2f} <span style="font-size:0.95rem; color:{pct_color}; font-weight:700;">({pct_sign}{candle_data['pct_change']:.2f}%)</span>
</div>
<div class="metric-sub" style="color:{candle_data['candle_color']};"><b>{candle_data['candle_type']}</b></div>
<div class="metric-sub">O: {candle_data['open']:,.2f} | H: {candle_data['high']:,.2f} | L: {candle_data['low']:,.2f}</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                with m_c2:
                    st.markdown(
                        f"""<div class="metric-card" style="border-left: 4px solid {candle_data['spread_color']};">
<div class="metric-title">2. BIÊN ĐỘ (SPREAD) vs MA20</div>
<div class="metric-value" style="color:{candle_data['spread_color']};">
{candle_data['spread']:,.2f} <span style="font-size:0.95rem; color:#94A3B8;">({candle_data['spread_ratio']:.2f}x MA20)</span>
</div>
<div class="metric-sub" style="color:{candle_data['spread_color']};"><b>{candle_data['spread_type']}</b></div>
<div class="metric-sub">MA20 Spread: {candle_data['ma20_spread']:,.2f} | Thân nến: {candle_data['body_pct']:.0f}%</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                with m_c3:
                    st.markdown(
                        f"""<div class="metric-card" style="border-left: 4px solid {candle_data['vol_color']};">
<div class="metric-title">3. KHỐI LƯỢNG (VOL) vs MA20</div>
<div class="metric-value" style="color:{candle_data['vol_color']};">
{candle_data['volume']:,.0f} <span style="font-size:0.95rem; color:#94A3B8;">({candle_data['vol_ratio']:.2f}x MA20)</span>
</div>
<div class="metric-sub" style="color:{candle_data['vol_color']};"><b>{candle_data['vol_type']}</b></div>
<div class="metric-sub">MA20 Vol: {candle_data['ma20_vol']:,.0f} CP ({candle_data['vol_change_pct']:+.1f}% vs trước)</div>
</div>""",
                        unsafe_allow_html=True,
                    )
                with m_c4:
                    st.markdown(
                        f"""<div class="metric-card" style="border-left: 4px solid {candle_data['close_zone_color']};">
<div class="metric-title">4. VỊ TRÍ ĐÓNG CỬA & RÂU NẾN</div>
<div class="metric-value" style="color:{candle_data['close_zone_color']};">
{candle_data['close_pos_pct']:.0f}% <span style="font-size:0.95rem; color:#94A3B8;">({candle_data['close_pos']:.2f})</span>
</div>
<div class="metric-sub" style="color:{candle_data['close_zone_color']};"><b>{candle_data['close_zone']}</b></div>
<div class="metric-sub">Râu trên: {candle_data['upper_wick_pct']:.0f}% | Râu dưới: {candle_data['lower_wick_pct']:.0f}%</div>
</div>""",
                        unsafe_allow_html=True,
                    )

                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)

                # Khung Callout nổi bật: Nhãn VSA và Diễn giải Hành Vi Cung Cầu Smart Money
                vsa_title = f"{candle_data['vsa_short']} - {candle_data['vsa_signal']}" if candle_data["vsa_signal"] else "Nến dao động thông thường theo quy luật Cung - Cầu"
                badge_bg = candle_data["candle_color"] + "22"
                badge_border = candle_data["candle_color"]

                st.markdown(
                    f"""<div style="background: linear-gradient(135deg, #131B2E 0%, #0F172A 100%); border: 1.5px solid {badge_border}; border-radius: 10px; padding: 18px 22px; box-shadow: 0 4px 15px rgba(0,0,0,0.3); margin-bottom: 20px;">
<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; border-bottom: 1px solid #1E293B; padding-bottom: 10px;">
<div>
<span style="font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.8px; color: #94A3B8; font-weight: 600;">🧠 GIẢI MÃ HÀNH ĐỘNG GIÁ & KHỐI LƯỢNG (VSA DECODER)</span>
<div style="font-size: 1.25rem; font-weight: 800; color: #F8FAFC; margin-top: 4px;">{vsa_title}</div>
</div>
<div>
<span style="background-color: {badge_bg}; color: {badge_border}; font-size: 0.95rem; font-weight: 700; padding: 6px 14px; border-radius: 6px; border: 1px solid {badge_border};">
{candle_data['candle_type']}
</span>
</div>
</div>
<div style="font-size: 0.95rem; line-height: 1.6; color: #CBD5E1;">
{candle_data['action_narrative']}
</div>
</div>""",
                    unsafe_allow_html=True,
                )

                # =============================================================
                # PHẦN 2: TRỢ LÝ ĐA TÁC NHÂN (MULTI-AGENT SYSTEM): PHÂN TÍCH CUNG CẦU CHUYÊN SÂU
                # =============================================================
                render_ai_wyckoff_assistant_widget(df_bar_d1, selected_symbol, as_of_date=chosen_date, key_prefix="tab10")

                # =============================================================
                # PHẦN 3: BẢNG TRA CỨU NHẬT KÝ NẾN 25-30 PHIÊN GẦN NHẤT
                # =============================================================
                st.markdown("---")
                st.markdown("### 📋 Nhật Ký Nến & Hành Động Cung Cầu 30 Phiên Gần Nhất")
                st.caption("Bảng thống kê chi tiết từng phiên giao dịch. Nhấp chọn một dòng hoặc dùng bộ chọn ngày bên trên để xem bóc tách chi tiết từng cây nến.")

                display_tbl_cols = [
                    "Ngày", "Đóng Cửa", "% Thay Đổi", "Biên Độ (Spread)", "Tỷ Lệ Spread",
                    "Khối Lượng (CP)", "Tỷ Lệ Vol", "Vị Trí Đóng", "Râu Trên", "Râu Dưới",
                    "Ký Hiệu VSA", "Tín Hiệu VSA", "NN Mua Ròng (Tỷ)", "Cầu Chủ Động (CVD Delta)",
                    "Mansfield RS", "Cảnh Báo CVD", "Vị Thế MA", "Diễn Giải Hành Vi"
                ]

                valid_tbl_cols = [c for c in display_tbl_cols if c in recent_candles_df.columns]

                st.dataframe(
                    recent_candles_df[valid_tbl_cols].style.format({
                        "Đóng Cửa": "{:,.2f}",
                        "% Thay Đổi": "{:+.2f}%",
                        "Biên Độ (Spread)": "{:,.2f}",
                        "Khối Lượng (CP)": "{:,.0f}",
                        "NN Mua Ròng (Tỷ)": "{:+,.2f}",
                        "Cầu Chủ Động (CVD Delta)": "{:+,.0f}",
                        "Mansfield RS": "{:+,.2f}",
                    }, na_rep="—"),
                    use_container_width=True,
                    height=520,
                    hide_index=True,
                )

                # Export CSV / Excel Buttons
                st.markdown("#### 📥 Xuất Dữ Liệu Bảng Nến (Bar-by-Bar Export):")
                exp_c1, exp_c2, exp_c3 = st.columns([1.5, 1.5, 3.0])
                csv_bytes = recent_candles_df[valid_tbl_cols].to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")

                excel_buffer = io.BytesIO()
                with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                    recent_candles_df[valid_tbl_cols].to_excel(
                        writer, sheet_name=f"{selected_symbol}_BarByBar"[:31], index=False
                    )
                excel_bytes = excel_buffer.getvalue()

                with exp_c1:
                    st.download_button(
                        label="📄 Tải Bảng Nến (.CSV)",
                        data=csv_bytes,
                        file_name=f"Nhat_Ky_Nen_{selected_symbol}_30P.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
                with exp_c2:
                    st.download_button(
                        label="📊 Tải Bảng Nến (.XLSX)",
                        data=excel_bytes,
                        file_name=f"Nhat_Ky_Nen_{selected_symbol}_30P.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )
                with exp_c3:
                    st.caption("✅ File xuất đầy đủ 18 trường định lượng: hình học nến, tỷ lệ Vol/MA20, khối ngoại ròng, CVD Delta và Mansfield RS.")

    # =========================================================================
    # TAB BATCH: CHẠY TỰ ĐỘNG PHÂN TÍCH ĐA TẦNG HÀNG LOẠT (BATCH MULTI-AGENT)
    # =========================================================================
    with tab_batch:
        st.markdown("## ⚡ Chạy Tự Động Phân Tích Đa Tầng Hàng Loạt (Batch Multi-Agent & Fact Sheet Exporter)")
        st.caption(
            "Tự động chạy tuần tự Hệ thống Đa Tác Nhân (lookback=20 phiên) và trích xuất Bảng Nhật Ký Nến 30 phiên (18 cột UTF-8-SIG) "
            "cho cả danh mục, đóng gói thành cặp file đối soát (.MD + .CSV) và nén .ZIP theo ngày."
        )

        batch_as_of_str = global_as_of_str if global_as_of_str else ""
        st.info(
            f"📅 **Mốc dữ liệu đồng bộ từ Sidebar:** `{batch_as_of_str if batch_as_of_str else 'Phiên mới nhất (' + max_avail_date.strftime('%Y-%m-%d') + ')'}` | "
            f"**Chu kỳ Multi-Agent:** `20 phiên (1 Tháng)` | **Nhật ký nến:** `30 phiên`"
        )

        pools = _sync_leader_scan_pools()
        wl_syms = [str(s).strip().upper() for s in get_watchlist() if str(s).strip()]

        radar_items = get_resilient_watchlist()
        radar_file_syms: List[str] = []
        seen_rf = set()
        for it in radar_items:
            rsym = str(it.get("symbol", "")).strip().upper()
            if rsym and rsym not in seen_rf:
                seen_rf.add(rsym)
                radar_file_syms.append(rsym)

        def _fmt_src_label(prefix: str, syms_list: List[str], empty_hint: str = "0 mã - cần quét trước") -> str:
            return f"{prefix} ({len(syms_list)} mã)" if syms_list else f"{prefix} ({empty_hint})"

        source_registry = [
            ("wl", f"⭐ Toàn bộ Quick Watchlist ({len(wl_syms)} mã)", wl_syms),
            ("radar", f"🛡️ Toàn bộ Radar Đề Kháng ({len(radar_file_syms)} mã)", radar_file_syms),
            ("resilient_t5", _fmt_src_label("🛡️ Cổ Phiếu Đề Kháng & Radar T+5", pools.get("resilient_t5", [])), pools.get("resilient_t5", [])),
            ("vsa_vcp", _fmt_src_label("🔍 Bảng Quét Tín Hiệu VSA - VCP", pools.get("vsa_vcp", [])), pools.get("vsa_vcp", [])),
            ("bottom_first", _fmt_src_label("🚀 Cổ Phiếu Tạo Đáy Trước VN-Index", pools.get("bottom_first", [])), pools.get("bottom_first", [])),
            ("foreign_cvd", _fmt_src_label("🌊 NN Mua Ròng & Cầu Chủ Động Tuần", pools.get("foreign_cvd", [])), pools.get("foreign_cvd", [])),
            ("above_ma100_200", _fmt_src_label("📈 Cổ Phiếu Trên MA100 & MA200", pools.get("above_ma100_200", [])), pools.get("above_ma100_200", [])),
            ("confluence", _fmt_src_label("🧩 Tổng Hợp Hội Tụ", pools.get("confluence", [])), pools.get("confluence", [])),
            ("custom", "✍️ Nhập tay danh sách mã tùy chỉnh", []),
        ]
        source_keys = [item[0] for item in source_registry]
        source_labels = {item[0]: item[1] for item in source_registry}
        source_syms_map = {item[0]: item[2] for item in source_registry}

        selected_source_keys = st.multiselect(
            "Chọn nguồn danh mục cổ phiếu cần chạy tự động (có thể chọn kết hợp nhiều nguồn):",
            options=source_keys,
            default=["wl"],
            format_func=lambda k: source_labels.get(k, k),
            key="batch_source_multiselect",
        )

        custom_syms: List[str] = []
        if "custom" in selected_source_keys:
            if "batch_custom_text" not in st.session_state:
                st.session_state["batch_custom_text"] = "VNINDEX, FPT, CTS, PVD, NVB"
            cust_c1, cust_c2 = st.columns([3.5, 1.5])
            with cust_c1:
                raw_custom = st.text_input(
                    "Nhập các mã phân cách bằng dấu phẩy:",
                    value=st.session_state["batch_custom_text"],
                    key="batch_custom_input",
                )
                st.session_state["batch_custom_text"] = raw_custom
                custom_syms = parse_symbol_list(raw_custom)
            with cust_c2:
                st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
                if st.button("💾 Lưu nhanh vào Watchlist", key="btn_save_batch_custom_wl", use_container_width=True):
                    added_cnt = 0
                    for s_add in custom_syms:
                        if s_add not in ("VNINDEX", "VN-INDEX", "^VNINDEX", "VN30", "HNXINDEX"):
                            if add_to_watchlist(s_add):
                                added_cnt += 1
                    st.success(f"✅ Đã lưu {added_cnt} mã vào Quick Watchlist!")

        # Gộp & khử trùng theo đúng thứ tự nguồn đã chọn
        merged_symbols: List[str] = []
        seen_merged = set()
        empty_selected_labels: List[str] = []
        for sk in selected_source_keys:
            sk_syms = custom_syms if sk == "custom" else source_syms_map.get(sk, [])
            if not sk_syms and sk != "custom":
                empty_selected_labels.append(source_labels.get(sk, sk))
            for s in sk_syms:
                s_clean = str(s).strip().upper()
                if s_clean and s_clean not in seen_merged:
                    seen_merged.add(s_clean)
                    merged_symbols.append(s_clean)

        if empty_selected_labels:
            st.caption(
                f"⚠️ Nguồn chưa có dữ liệu trong phiên hiện tại: {', '.join(empty_selected_labels)}. "
                "Bạn hãy sang **Bước 2: Tầm Soát Dẫn Sóng** bấm quét trước để nạp mã."
            )

        if merged_symbols:
            st.markdown(f"**📋 Tổng {len(merged_symbols)} mã duy nhất sau khi gộp:** `{', '.join(merged_symbols)}`")
            batch_symbols = st.multiselect(
                "Bỏ chọn nhanh từng mã trước khi chạy (tùy chọn):",
                options=merged_symbols,
                default=merged_symbols,
                key=f"batch_final_filter_{'_'.join(selected_source_keys)}_{len(merged_symbols)}",
            )
        else:
            batch_symbols = []
            st.caption("Chưa có mã nào được chọn. Hãy chọn ít nhất 1 nguồn có dữ liệu hoặc tick `✍️ Nhập tay danh sách mã tùy chỉnh`.")

        b_act1, b_act2, b_act3 = st.columns([1.1, 0.9, 1.5])
        with b_act1:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            run_batch_btn = st.button(
                "🚀 Khởi Chạy Phân Tích Hàng Loạt",
                type="primary",
                disabled=(len(batch_symbols) == 0),
                use_container_width=True,
                key="btn_run_batch_multi_agent",
            )
        with b_act2:
            ap_top_n = st.number_input(
                "Số lượng cổ phiếu Top lọc tự động",
                min_value=3,
                max_value=20,
                value=10,
                step=1,
                key="autopilot_top_n_input",
            )
        with b_act3:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            run_autopilot_btn = st.button(
                "🤖 Chạy Auto-Pilot Toàn Diện (Lọc Top Mã + Kế Hoạch Danh Mục Ngày Mai)",
                type="secondary",
                use_container_width=True,
                key="btn_run_daily_autopilot",
            )

        if run_autopilot_btn:
            ap_prog = st.progress(0.0)
            ap_status = st.empty()

            def _ap_prog(stage: str, cur: int, total: int, sym: str) -> None:
                if stage == "funnel":
                    ap_prog.progress(min(0.45, (cur / max(1, total)) * 0.45))
                    ap_status.caption(f"🔍 [Phễu 3 Tầng {cur}/{total}] Đang sàng lọc mã: **{sym}**...")
                else:
                    ap_prog.progress(min(1.0, 0.45 + (cur / max(1, total)) * 0.55))
                    ap_status.caption(f"🤖 [Batch Multi-Agent {cur}/{total}] Đang phân tích & đóng gói: **{sym}**...")

            with st.spinner("Đang chạy Daily Auto-Pilot (Lọc Phễu 3 Tầng -> Batch Multi-Agent -> Tờ Trình Ngày Mai)..."):
                ap_res = run_daily_autopilot(
                    data_dir=Path(data_dir_input),
                    benchmark_symbol=benchmark_sym or DEFAULT_BENCHMARK,
                    as_of_date=batch_as_of_str if batch_as_of_str else None,
                    top_n=int(ap_top_n),
                    progress_callback=_ap_prog,
                )
                st.session_state["autopilot_result"] = ap_res
                st.session_state["batch_multi_agent_result"] = ap_res.get("batch_result")
                ap_prog.empty()
                ap_status.empty()

        ap_out = st.session_state.get("autopilot_result")
        if ap_out:
            st.markdown("---")
            st.markdown(f"### 🤖 Kết Quả Daily Auto-Pilot ({ap_out.get('date_tag')})")
            d_sync = ap_out.get("drive_sync", {})
            if d_sync.get("synced"):
                st.info(f"☁️ Đã đồng bộ **{d_sync.get('files_copied', 0)}** file lên Google Drive: `{d_sync.get('drive_dir')}`")

            top_cands = ap_out.get("top_candidates_df", pd.DataFrame())
            if top_cands is not None and not top_cands.empty:
                st.markdown(f"#### 🏆 Top {len(top_cands)} Cổ Phiếu Tinh Hoa Từ Phễu Lọc Tự Động 3 Tầng")
                st.dataframe(top_cands, use_container_width=True, hide_index=True)

            ap_dl_c1, ap_dl_c2 = st.columns(2)
            with ap_dl_c1:
                st.download_button(
                    label=f"📋 Tải Tờ Trình Kế Hoạch Hành Động Ngày Mai ({ap_out.get('action_plan_filename')})",
                    data=ap_out.get("action_plan_md", ""),
                    file_name=ap_out.get("action_plan_filename", "Ke_Hoach_Hanh_Dong.md"),
                    mime="text/markdown",
                    type="primary",
                    use_container_width=True,
                    key="btn_dl_autopilot_plan",
                )
            with ap_dl_c2:
                with st.expander("👁️ Xem Nhanh Tờ Trình Kế Hoạch Hành Động Ngày Mai", expanded=False):
                    st.markdown(ap_out.get("action_plan_md", ""))

        if run_batch_btn and batch_symbols:
            prog_bar = st.progress(0.0)
            status_txt = st.empty()

            def _batch_prog(cur: int, total: int, sym: str) -> None:
                prog_bar.progress(min(1.0, cur / max(1, total)))
                status_txt.caption(f"⏳ Đang phân tích Đa Tác Nhân & xuất Fact Sheet ({cur}/{total}): **{sym}**...")

            with st.spinner("Đang chạy Batch Multi-Agent & đóng gói file đối soát..."):
                batch_res = run_batch_multi_agent_export(
                    symbols=batch_symbols,
                    data_dir=Path(data_dir_input),
                    benchmark_symbol=benchmark_sym or DEFAULT_BENCHMARK,
                    as_of_date=batch_as_of_str if batch_as_of_str else None,
                    lookback_bars=20,
                    candle_bars=30,
                    progress_callback=_batch_prog,
                )
                st.session_state["batch_multi_agent_result"] = batch_res
                prog_bar.empty()
                status_txt.empty()

        batch_out = st.session_state.get("batch_multi_agent_result")
        if batch_out:
            summary_df = batch_out.get("summary_df", pd.DataFrame())
            err_list = batch_out.get("errors", [])
            per_sym = batch_out.get("results", [])

            st.success(
                f"✅ Hoàn tất phân tích **{len(per_sym)}** mã (Thư mục lưu: `{batch_out.get('export_dir')}`)."
            )
            if err_list:
                err_msg = " | ".join(f"{e['symbol']}: {e['reason']}" for e in err_list)
                st.warning(f"⚠️ Bỏ qua {len(err_list)} mã lỗi/thiếu dữ liệu: {err_msg}")

            if not summary_df.empty:
                st.markdown("### 📋 Bảng Tóm Tắt Nhanh Kết Quả Danh Mục")
                st.dataframe(
                    summary_df.style.format({"Giá Hiện Tại": "{:,.2f}"}),
                    use_container_width=True,
                    hide_index=True,
                )

            st.download_button(
                label=f"📦 Tải Toàn Bộ Danh Mục (.ZIP) — {batch_out.get('zip_filename', 'Batch_Audit.zip')}",
                data=batch_out.get("zip_bytes", b""),
                file_name=batch_out.get("zip_filename", "Batch_Audit.zip"),
                mime="application/zip",
                type="primary",
                use_container_width=True,
                key="btn_download_batch_zip",
            )

            if per_sym:
                st.markdown("### 📂 Tải Lẻ Từng Mã Phục Vụ Đối Soát (/audit)")
                for item in per_sym:
                    sym_i = item["symbol"]
                    with st.expander(
                        f"📌 {sym_i} — Giá: {item['close_now']:,.2f} | {item['recommendation']} (Confluence: {item['confluence_score']}/100)",
                        expanded=False,
                    ):
                        dl_c1, dl_c2 = st.columns(2)
                        with dl_c1:
                            st.download_button(
                                label=f"📄 Tải Báo Cáo (.MD) — {item['md_filename']}",
                                data=item["md_text"],
                                file_name=item["md_filename"],
                                mime="text/markdown",
                                use_container_width=True,
                                key=f"batch_dl_md_{sym_i}",
                            )
                        with dl_c2:
                            st.download_button(
                                label=f"📊 Tải Nhật Ký Nến 30P (.CSV) — {item['csv_filename']}",
                                data=item["csv_bytes"],
                                file_name=item["csv_filename"],
                                mime="text/csv",
                                use_container_width=True,
                                key=f"batch_dl_csv_{sym_i}",
                            )

    # =========================================================================
    # TAB 11: TẦM SOÁT CỔ PHIẾU KHÁNG THỊ TRƯỜNG & DẪN SÓNG (RESILIENT LEADERS)
    # =========================================================================
    with tab11:
        st.subheader("🛡️ TẦM SOÁT CỔ PHIẾU KHÁNG THỊ TRƯỜNG & DẪN SÓNG (DYNAMIC RESILIENT LEADERS)")
        st.markdown(
            "Chiến lược săn tìm **Siêu Cổ Phiếu Dẫn Sóng**: Phát hiện những mã giữ nhịp giá vững vàng, "
            "tăng ngược dòng hoặc giảm rất ít khi VN-Index điều chỉnh, nâng đáy trước (Higher Low) và cạn cung khi rung lắc."
        )

        tab11_as_of_date = global_as_of_str if global_as_of_str else None
        res_scanner = ResilientMarketScanner()

        # 1. THANH ĐIỀU KHIỂN CHU KỲ LINH ĐỘNG
        st.markdown("### 1. ⚙️ Thiết Lập Chu Kỳ Điều Chỉnh Thị Trường")
        ctrl_c1, ctrl_c2, ctrl_c3 = st.columns([1.6, 1.2, 1.2])
        with ctrl_c1:
            swing_mode = st.radio(
                "Chế độ xác định nhịp chỉnh VN-Index:",
                options=["Tự động theo nhịp chỉnh VNI gần nhất", "Tùy chọn mốc đỉnh VNI (Date Input)"],
                index=0,
                horizontal=True,
                key="tab11_swing_mode",
            )

        # Load benchmark VNI for swing detection
        vni_raw = load_benchmark_data(data_dir=Path(data_dir_input), benchmark_symbol=benchmark_sym or DEFAULT_BENCHMARK)
        if vni_raw is not None and not vni_raw.empty:
            latest_system_date_ts = pd.to_datetime(vni_raw["date"]).max()
            latest_system_date_str = latest_system_date_ts.strftime("%Y-%m-%d")
        else:
            latest_system_date_ts = pd.to_datetime("today")
            latest_system_date_str = latest_system_date_ts.strftime("%Y-%m-%d")

        # Xác định chính xác chế độ REPLAY hay LIVE dựa trên so sánh ngày chuẩn hóa
        is_replay_mode = False
        if tab11_as_of_date:
            try:
                as_of_dt = pd.to_datetime(tab11_as_of_date)
                is_replay_mode = bool(as_of_dt < latest_system_date_ts)
            except Exception:
                is_replay_mode = str(tab11_as_of_date) < latest_system_date_str

        vni_swing = (
            res_scanner.detect_recent_market_swings(vni_raw, window=40, as_of_date=tab11_as_of_date)
            if vni_raw is not None
            else {}
        )

        default_peak_date = vni_swing.get("swing_high_date", "2026-10-23")

        with ctrl_c2:
            if swing_mode == "Tùy chọn mốc đỉnh VNI (Date Input)":
                custom_peak_input = st.date_input(
                    "Mốc Đỉnh Bắt Đầu Nhịp Chỉnh:",
                    value=pd.to_datetime(default_peak_date).date(),
                    key="tab11_custom_peak_date",
                )
                chosen_start_date = str(custom_peak_input)
                actual_mode = "custom"
            else:
                st.info(f"📍 Tự động chọn đỉnh VNI: **{default_peak_date}**")
                chosen_start_date = default_peak_date
                actual_mode = "auto_swing"

        with ctrl_c3:
            min_res_pct = st.slider(
                "Tỷ lệ giữ nhịp tối thiểu (%):",
                min_value=40,
                max_value=90,
                value=60,
                step=5,
                key="tab11_min_res_slider",
            )

        filter_c1, filter_c2 = st.columns([2.0, 1.5])
        with filter_c1:
            min_avg_vol_val = st.slider(
                "Thanh khoản TB tối thiểu (Vol MA20):",
                min_value=50_000,
                max_value=1_000_000,
                value=150_000,
                step=25_000,
                format="%d CP",
                help="Loại bỏ toàn bộ cổ phiếu rác, thanh khoản ảo dưới ngưỡng thiết lập.",
                key="tab11_min_avg_vol_slider",
            )
        with filter_c2:
            exchange_choice = st.selectbox(
                "Sàn giao dịch:",
                options=["Tất cả", "Chỉ HOSE & HNX", "Loại bỏ UPCoM"],
                index=0,
                help="Lọc danh sách cổ phiếu theo sàn niêm yết.",
                key="tab11_exchange_filter_select",
            )

        # Banner Metric tóm tắt thị trường
        b_c1, b_c2, b_c3, b_c4, b_c5 = st.columns(5)
        with b_c1:
            st.metric(
                "🏔️ Mốc Đỉnh VNI",
                f"{vni_swing.get('swing_high_price', 0):,.1f}",
                f"Ngày: {vni_swing.get('swing_high_date', 'N/A')}",
            )
        with b_c2:
            st.metric(
                "📉 Mốc Đáy VNI",
                f"{vni_swing.get('swing_low_price', 0):,.1f}",
                f"Ngày: {vni_swing.get('swing_low_date', 'N/A')}",
            )
        with b_c3:
            st.metric(
                "📍 Mốc Hiện Tại",
                f"{vni_swing.get('current_price', 0):,.1f}",
                f"Ngày: {vni_swing.get('current_date', 'N/A')}",
            )
        with b_c4:
            st.metric(
                "🔴 Phiên VNI Giảm Đỏ",
                f"{vni_swing.get('down_sessions_count', 0)} phiên",
                f"Tổng: {vni_swing.get('total_sessions', 0)} phiên",
            )
        with b_c5:
            st.metric(
                "⚡ % Biến Động VNI",
                f"{vni_swing.get('vni_cumulative_return', 0.0):+.2f}%",
                f"MDD: {vni_swing.get('max_drawdown', 0.0):.2f}%",
            )

        st.markdown("---")

        # Nút bấm quét thị trường
        scan_btn_c1, scan_btn_c2 = st.columns([1.6, 3.4])
        with scan_btn_c1:
            run_resilient_scan = st.button(
                "🚀 Tầm Soát Danh Mục Kháng Thị Trường",
                type="primary",
                use_container_width=True,
                key="btn_run_resilient_scan",
            )
        with scan_btn_c2:
            st.caption(
                f"🔍 Quét toàn bộ cổ phiếu thanh khoản > {min_avg_vol_val:,} CP/phiên, sàn {exchange_choice}, "
                "đo lường độ giữ giá từng phiên so với VN-Index và phát hiện dòng tiền nâng đáy."
            )

        # Session state lưu kết quả quét
        if "resilient_scan_df" not in st.session_state:
            st.session_state["resilient_scan_df"] = None

        if run_resilient_scan:
            prog_bar = st.progress(0.0)
            status_txt = st.empty()

            def update_progress(cur, total, sym):
                prog = min(1.0, cur / max(1, total))
                prog_bar.progress(prog)
                status_txt.caption(f"Đang phân tích ({cur}/{total}): Mã **{sym}**...")

            with st.spinner("Đang lượng hóa tỷ lệ giữ nhịp và cấu trúc nến toàn thị trường..."):
                scan_res = res_scanner.scan_resilient_stocks(
                    data_dir=Path(data_dir_input),
                    benchmark_symbol=benchmark_sym or DEFAULT_BENCHMARK,
                    mode=actual_mode,
                    custom_start_date=chosen_start_date,
                    as_of_date=tab11_as_of_date,
                    min_resilience_ratio=min_res_pct / 100.0,
                    min_avg_volume=float(min_avg_vol_val),
                    exchange_filter=exchange_choice,
                    progress_callback=update_progress,
                )
                st.session_state["resilient_scan_df"] = scan_res
                _update_leader_pool("resilient_t5", scan_res)
                prog_bar.empty()
                status_txt.empty()

        res_df = st.session_state["resilient_scan_df"]
        if isinstance(res_df, pd.DataFrame) and not res_df.empty:
            _update_leader_pool("resilient_t5", res_df)

        # 2. BẢNG BÁO CÁO XẾP HẠNG ĐỀ KHÁNG
        st.markdown("### 2. 📊 Bảng Xếp Hạng Cổ Phiếu Đề Kháng & Dẫn Sóng")
        selected_res_sym = selected_symbol
        if res_df is not None and not res_df.empty:
            st.success(
                f"🎯 Tìm thấy **{len(res_df)}** mã cổ phiếu đạt tỷ lệ giữ nhịp >= {min_res_pct}% trong nhịp điều chỉnh!"
            )

            # Hiển thị Huy Hiệu Xanh (Success Badge) nếu phát hiện cổ phiếu Tạo Đáy 2 Sớm Hơn VN-Index
            if "🌟 Đáy 2 Sớm" in res_df.columns:
                hl_divergence_stocks = res_df[res_df["🌟 Đáy 2 Sớm"].astype(str).str.contains("Đáy 2", na=False)]["Mã CP"].tolist()
                if hl_divergence_stocks:
                    st.markdown(
                        f"""
                        <div style="background: rgba(16, 185, 129, 0.12); border-left: 4px solid #10B981; padding: 12px 18px; border-radius: 8px; margin-bottom: 14px;">
                            <div style="color: #10B981; font-weight: 700; font-size: 1.05rem; display: flex; align-items: center; gap: 8px;">
                                <span>🌟 PHÁT HIỆN DÒNG TIỀN NÂNG ĐÁY 2 SỚM HƠN VN-INDEX (HIGHER LOW DIVERGENCE)</span>
                            </div>
                            <div style="color: #E2E8F0; font-size: 0.95rem; margin-top: 4px; line-height: 1.5;">
                                Trong khi VN-Index tiếp tục thủng đáy dò mức thấp mới, các mã sau đã giữ vững đáy cũ và hình thành đáy sau cao hơn: 
                                <b style="color: #34D399; font-size: 1.05rem;">{', '.join(hl_divergence_stocks)}</b>.
                                <br/><span style="color: #94A3B8; font-size: 0.88rem;">👉 Đây là đặc trưng điển hình của nhóm Cổ phiếu Dẫn dắt (Leader) sẵn sàng bứt phá đầu tiên khi thị trường chung chững lại đà giảm.</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            # Đảm bảo hiển thị sạch sẽ định dạng chuỗi nếu cột đang ở kiểu số (tương thích mọi phiên bản pandas)
            def _fmt_pct_col(series: pd.Series, fmt: str) -> pd.Series:
                if pd.api.types.is_numeric_dtype(series):
                    return series.apply(lambda v: fmt.format(float(v)) if pd.notna(v) else "")
                def _safe_fmt(v):
                    if pd.isna(v) or v == "":
                        return ""
                    if isinstance(v, str) and "%" in v:
                        return v
                    try:
                        return fmt.format(float(v))
                    except (ValueError, TypeError):
                        return str(v)
                return series.apply(_safe_fmt)

            res_df["Tỷ Lệ Giữ Nhịp (%)"] = _fmt_pct_col(res_df["Tỷ Lệ Giữ Nhịp (%)"], "{:.1f}%")
            if "% Biến Động Nhịp" in res_df.columns:
                res_df["% Biến Động Nhịp"] = _fmt_pct_col(res_df["% Biến Động Nhịp"], "{:+.2f}%")
            if "Hiệu Suất Vượt VNI (Alpha)" in res_df.columns:
                res_df["Hiệu Suất Vượt VNI (Alpha)"] = _fmt_pct_col(res_df["Hiệu Suất Vượt VNI (Alpha)"], "{:+.2f}%")

            # Đảm bảo có đủ cột khối lượng & GTGD nếu dữ liệu từ lần quét cũ
            if "Khối Lượng (CP)" not in res_df.columns:
                res_df["Khối Lượng (CP)"] = 0
            if "Tỷ Lệ Vol" not in res_df.columns:
                res_df["Tỷ Lệ Vol"] = 1.0
            if "GTGD TB 20P (Tỷ)" not in res_df.columns:
                res_df["GTGD TB 20P (Tỷ)"] = 0.0
            if "Sàn" not in res_df.columns:
                res_df["Sàn"] = ""

            # Danh sách mã đã có trong Radar Watchlist
            existing_radar_symbols = {item.get("symbol") for item in get_resilient_watchlist()}

            # Chuẩn bị DataFrame cho Data Editor kèm cột tick chọn Checkbox
            editor_df = res_df.copy()
            if "⭐ Chọn Radar" not in editor_df.columns:
                editor_df.insert(0, "⭐ Chọn Radar", editor_df["Mã CP"].isin(existing_radar_symbols))

            desired_order = [
                "⭐ Chọn Radar", "Mã CP", "Sàn", "Phân Loại Dòng Tiền", "🌟 Đáy 2 Sớm", "Giá Hiện Tại",
                "Khối Lượng (CP)", "Tỷ Lệ Vol", "GTGD TB 20P (Tỷ)", "Tỷ Lệ Giữ Nhịp (%)",
                "Số Phiên Kháng / Phiên VNI Đỏ", "% Biến Động Nhịp", "Hiệu Suất Vượt VNI (Alpha)",
                "Đáy Sau Cao Hơn", "Mansfield RS", "Tín Hiệu Nến VSA", "Cạn Cung Khi Chỉnh"
            ]
            editor_df = editor_df[[c for c in desired_order if c in editor_df.columns]]

            target_symbols = res_df["Mã CP"].tolist()
            default_idx = (
                target_symbols.index(selected_symbol)
                if selected_symbol in target_symbols
                else 0
            )

            col_config = {
                "⭐ Chọn Radar": st.column_config.CheckboxColumn(
                    "⭐ Lưu Radar",
                    help="Tick chọn trực tiếp để thêm mã này vào Radar theo dõi T+5",
                    default=False,
                ),
                "Mã CP": st.column_config.TextColumn("Mã CP", width="small"),
                "Sàn": st.column_config.TextColumn("Sàn", width="small"),
                "Phân Loại Dòng Tiền": st.column_config.TextColumn("Phân Loại Dòng Tiền", width="medium"),
                "🌟 Đáy 2 Sớm": st.column_config.TextColumn(
                    "🌟 Đáy 2 Sớm",
                    help="Đáy 2 cao hơn VN-Index: Cổ phiếu giữ đáy hoặc nâng đáy trong khi VN-Index thủng đáy mới",
                    width="medium",
                ),
                "Giá Hiện Tại": st.column_config.NumberColumn("Giá Hiện Tại", format="%.2f"),
                "Khối Lượng (CP)": st.column_config.NumberColumn("Khối Lượng (CP)", format="%d"),
                "Tỷ Lệ Vol": st.column_config.NumberColumn("Vol / MA20", format="%.2fx"),
                "GTGD TB 20P (Tỷ)": st.column_config.NumberColumn("GTGD TB 20P (Tỷ)", format="%.2f"),
                "Tỷ Lệ Giữ Nhịp (%)": st.column_config.TextColumn("Tỷ Lệ Giữ Nhịp (%)"),
                "Số Phiên Kháng / Phiên VNI Đỏ": st.column_config.TextColumn("Số Phiên Kháng / VNI Đỏ"),
                "% Biến Động Nhịp": st.column_config.TextColumn("% Biến Động Nhịp"),
                "Hiệu Suất Vượt VNI (Alpha)": st.column_config.TextColumn("Alpha vs VNI"),
                "Đáy Sau Cao Hơn": st.column_config.TextColumn("Đáy Sau Cao Hơn"),
                "Mansfield RS": st.column_config.NumberColumn("Mansfield RS", format="%.2f"),
                "Tín Hiệu Nến VSA": st.column_config.TextColumn("Tín Hiệu Nến VSA"),
                "Cạn Cung Khi Chỉnh": st.column_config.TextColumn("Cạn Cung Khi Chỉnh"),
            }

            disabled_cols = [c for c in editor_df.columns if c != "⭐ Chọn Radar"]

            # Hiển thị bảng Data Editor tương tác trực tiếp
            edited_res_df = st.data_editor(
                editor_df,
                column_config=col_config,
                disabled=disabled_cols,
                hide_index=True,
                use_container_width=True,
                height=380,
                key="tab11_resilient_table_editor",
            )

            # Lấy danh sách các dòng được tick chọn
            ticked_rows = edited_res_df[edited_res_df["⭐ Chọn Radar"] == True]
            ticked_symbols = ticked_rows["Mã CP"].tolist()

            # Thanh điều khiển & nút hành động bên dưới bảng
            act_c1, act_c2, act_c3 = st.columns([1.8, 2.0, 1.4])
            with act_c1:
                selected_res_sym = st.selectbox(
                    "🔍 Chọn mã soi biểu đồ nến & MA20:",
                    options=target_symbols,
                    index=default_idx,
                    key="tab11_selected_res_sym",
                    help="Chọn mã để cập nhật biểu đồ nến so kèo đa tầng với VN-Index ở mục 4",
                )

            with act_c2:
                num_ticked = len(ticked_symbols)
                if num_ticked > 0:
                    btn_save_label = f"⭐ Lưu {num_ticked} Mã Đã Tick Vào Radar T+5"
                    btn_save_type = "primary"
                else:
                    btn_save_label = f"⭐ Lưu {selected_res_sym} Vào Radar T+5"
                    btn_save_type = "secondary"

                if st.button(btn_save_label, type=btn_save_type, use_container_width=True, key="btn_save_radar_action"):
                    anchor_date_val = str(tab11_as_of_date) if tab11_as_of_date else latest_system_date_str
                    radar_mode = "REPLAY" if is_replay_mode else "LIVE"

                    if num_ticked > 0:
                        added_count = 0
                        for _, r in ticked_rows.iterrows():
                            sym_t = r["Mã CP"]
                            ref_p = float(r.get("Giá Hiện Tại", 0.0))
                            cur_v = int(r.get("Khối Lượng (CP)", 0))
                            v_ratio = float(r.get("Tỷ Lệ Vol", 1.0))
                            res_ratio_str = str(r.get("Tỷ Lệ Giữ Nhịp (%)", ""))
                            alpha_str = str(r.get("Hiệu Suất Vượt VNI (Alpha)", ""))
                            gtgd_val = float(r.get("GTGD TB 20P (Tỷ)", 0.0))
                            notes_t = f"Giữ nhịp {res_ratio_str} | Alpha {alpha_str} | Vol {cur_v:,} ({v_ratio:.1f}x MA20) | GTGD {gtgd_val:.1f} tỷ"
                            add_to_resilient_watchlist(
                                symbol=sym_t,
                                anchor_date=anchor_date_val,
                                entry_ref_price=ref_p,
                                mode=radar_mode,
                                notes=notes_t,
                                data_dir=Path(data_dir_input),
                                latest_market_date=latest_system_date_str,
                            )
                            added_count += 1
                        st.toast(f"Đã lưu thành công {added_count} mã vào Radar với mốc T+0 là ngày {anchor_date_val} ({radar_mode})!", icon="⭐")
                        st.rerun()
                    else:
                        sel_row = res_df[res_df["Mã CP"] == selected_res_sym].iloc[0]
                        sel_ref_price = float(sel_row.get("Giá Hiện Tại", 0.0))
                        sel_vol = int(sel_row.get("Khối Lượng (CP)", 0))
                        sel_res_str = str(sel_row.get("Tỷ Lệ Giữ Nhịp (%)", ""))
                        sel_alpha_str = str(sel_row.get("Hiệu Suất Vượt VNI (Alpha)", ""))
                        sel_gtgd = float(sel_row.get("GTGD TB 20P (Tỷ)", 0.0))
                        saved_rec = add_to_resilient_watchlist(
                            symbol=selected_res_sym,
                            anchor_date=anchor_date_val,
                            entry_ref_price=sel_ref_price,
                            mode=radar_mode,
                            notes=f"Giữ nhịp {sel_res_str} | Alpha {sel_alpha_str} | Vol {sel_vol:,} | GTGD {sel_gtgd:.1f} tỷ",
                            data_dir=Path(data_dir_input),
                            latest_market_date=latest_system_date_str,
                        )
                        saved_price = float(saved_rec.get("anchor_price", sel_ref_price))
                        st.toast(f"Đã lưu {selected_res_sym} vào Radar với mốc T+0 là ngày {anchor_date_val} tại mức giá {saved_price:,.2f} ({radar_mode})!", icon="⭐")
                        st.rerun()

            with act_c3:
                if st.button(f"🚀 Chọn {selected_res_sym} Phân Tích", use_container_width=True, key=f"btn_switch_sym_{selected_res_sym}"):
                    st.session_state["selected_symbol"] = selected_res_sym
                    st.rerun()

            if ticked_symbols:
                st.info(f"📌 Đang tick chọn **{len(ticked_symbols)}** mã: `{', '.join(ticked_symbols)}`. Bấm nút màu xanh ở trên để lưu toàn bộ vào Radar T+5!")
        else:
            if res_df is not None and res_df.empty:
                st.warning(
                    f"Không có cổ phiếu nào đạt tỷ lệ giữ nhịp >= {min_res_pct}%. Hãy thử hạ ngưỡng tỷ lệ xuống."
                )
            else:
                st.info(
                    "💡 Bấm nút **'🚀 Tầm Soát Danh Mục Kháng Thị Trường'** ở trên để bắt đầu quét các cổ phiếu dẫn sóng."
                )

        st.markdown("---")

        # 3. KHU VỰC "RADAR THEO DÕI ĐỘNG (KIỂM CHỨNG BÁN BÙ VS BỨT PHÁ)"
        st.markdown("### 3. 🎯 Radar Theo Dõi Động (Kiểm Chứng Bán Bù vs Bứt Phá)")

        # Tự động nhận diện ngữ cảnh: REPLAY LỊCH SỬ vs LIVE THỜI GIAN THỰC
        if is_replay_mode:
            st.markdown(
                f"""
                <div style="background: linear-gradient(90deg, rgba(168, 85, 247, 0.20) 0%, rgba(147, 51, 234, 0.10) 100%);
                            border-left: 5px solid #A855F7; border-radius: 8px; padding: 12px 16px; margin-bottom: 15px;">
                    <div style="color: #E9D5FF; font-weight: 700; font-size: 1.05rem;">
                        🧪 CHẾ ĐỘ REPLAY LỊCH SỬ (Ngày quan sát: {tab11_as_of_date})
                    </div>
                    <div style="color: #C084FC; font-size: 0.88rem; margin-top: 4px;">
                        Hệ thống đang kiểm chứng tức thì diễn biến T+1, T+2, T+3... sau ngày neo T+0 để xem cổ phiếu thực sự bùng nổ dẫn sóng hay bị bán bù gãy nền mà không cần chờ đợi.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
                <div style="background: linear-gradient(90deg, rgba(34, 197, 94, 0.20) 0%, rgba(22, 163, 74, 0.10) 100%);
                            border-left: 5px solid #22C55E; border-radius: 8px; padding: 12px 16px; margin-bottom: 15px;">
                    <div style="color: #DCFCE7; font-weight: 700; font-size: 1.05rem;">
                        🟢 CHẾ ĐỘ LIVE RADAR (Thời gian thực - Ngày {latest_system_date_str})
                    </div>
                    <div style="color: #86EFAC; font-size: 0.88rem; margin-top: 4px;">
                        Theo dõi trực tiếp danh mục cổ phiếu kháng thị trường cho các phiên giao dịch tới để sẵn sàng kích hoạt điểm mua gia tăng hoặc quản trị rủi ro.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Tự động dọn dẹp các mã đang bị lưu sai mode="LIVE" khi anchor_date < latest_date
        sanitize_radar_records_mode(Path(data_dir_input), latest_market_date=latest_system_date_str)
        recalibrate_radar_anchor_prices(Path(data_dir_input))

        audited_wl = audit_radar_records(Path(data_dir_input), current_view_date=tab11_as_of_date)

        # Thanh công cụ & phân tách nhóm Replay vs Live
        if audited_wl:
            replay_items = [it for it in audited_wl if it.get("mode") == "REPLAY"]
            live_items = [it for it in audited_wl if it.get("mode") != "REPLAY"]
            violated_items = [
                it for it in audited_wl
                if it.get("status_type") == "VIOLATED" or "BÁN BÙ" in it.get("status", "")
            ]

            filter_r1, filter_r2 = st.columns([3.2, 1.8])
            with filter_r1:
                radar_view_tab = st.radio(
                    "Bộ lọc danh mục Radar:",
                    options=[
                        f"Tất cả ({len(audited_wl)})",
                        f"🧪 Kiểm Nghiệm Quá Khứ (Replay) ({len(replay_items)})",
                        f"🟢 Theo Dõi Thực Chiến (Live) ({len(live_items)})",
                    ],
                    index=1 if is_replay_mode and replay_items else (2 if not is_replay_mode and live_items else 0),
                    horizontal=True,
                    key="tab11_radar_view_mode_radio",
                )

            with filter_r2:
                if len(violated_items) > 0:
                    btn_clean_label = f"🧹 Dọn Dẹp {len(violated_items)} Mã Đã Vi Phạm (Bán Bù)"
                    btn_clean_type = "primary"
                else:
                    btn_clean_label = "🧹 Dọn Dẹp Mã Bán Bù (0 vi phạm)"
                    btn_clean_type = "secondary"

                if st.button(btn_clean_label, type=btn_clean_type, use_container_width=True, key="btn_clean_violated_radar"):
                    removed = clean_violated_radar_records(Path(data_dir_input), current_view_date=tab11_as_of_date)
                    st.toast(f"Đã dọn dẹp {removed} mã vi phạm bán bù khỏi Radar!", icon="🧹")
                    st.rerun()

            # Lọc danh sách theo nhóm được chọn
            if "Replay" in radar_view_tab:
                display_wl = replay_items
            elif "Live" in radar_view_tab:
                display_wl = live_items
            else:
                display_wl = audited_wl

            if display_wl:
                for item in display_wl:
                    s_sym = item.get("symbol")
                    s_stat = item.get("status", "")
                    s_gain = item.get("pct_gain", 0.0)
                    s_entry = float(item.get("anchor_price") or item.get("entry_ref_price", 0.0))
                    s_cur = float(item.get("current_price", 0.0))
                    s_anchor_date = item.get("anchor_date") or item.get("added_date", "")
                    s_rec = item.get("recommendation", "")
                    s_days = item.get("days_elapsed", 0)
                    s_mode = item.get("mode", "LIVE")
                    s_ma20 = float(item.get("anchor_ma20", 0.0))
                    s_cur_ma20 = float(item.get("current_ma20", 0.0))
                    s_sup = float(item.get("swing_low_support", 0.0))
                    s_max_g = float(item.get("max_gain_pct", s_gain))
                    s_max_d = float(item.get("max_drawdown_pct", s_gain))

                    badge_mode = "🧪 [REPLAY]" if s_mode == "REPLAY" else "🟢 [LIVE]"

                    with st.expander(
                        f"**{s_sym}** {badge_mode} — {s_stat} (Lãi/Lỗ: {s_gain:+.2f}%) | Mốc T+0: {s_anchor_date}",
                        expanded=True,
                    ):
                        rc1, rc2, rc3, rc4 = st.columns([1.5, 1.5, 3.2, 1.0])
                        with rc1:
                            st.metric("Giá Neo T+0", f"{s_entry:,.2f}", f"Hỗ trợ: {s_sup:,.2f}")
                            st.caption(f"MA20 neo: {s_ma20:,.2f}")
                        with rc2:
                            st.metric("Giá Hiện Tại", f"{s_cur:,.2f}", f"{s_gain:+.2f}%")
                            st.caption(f"Đỉnh nhịp: +{s_max_g:.1f}% | Đáy nhịp: {s_max_d:+.1f}%")
                        with rc3:
                            st.markdown(f"**Trạng thái:** `{s_stat}` (Chu kỳ: **T+{s_days}** phiên)")
                            st.markdown(f"**Định hướng:** {s_rec}")
                            if item.get("notes"):
                                st.caption(f"📝 {item.get('notes')}")
                        with rc4:
                            if st.button("🗑️ Xóa", key=f"del_tab11_wl_{s_sym}_{s_anchor_date}", use_container_width=True):
                                remove_from_resilient_watchlist(s_sym, anchor_date=s_anchor_date)
                                st.toast(f"Đã xóa {s_sym} (mốc {s_anchor_date}) khỏi Radar!", icon="🗑️")
                                st.rerun()
            else:
                st.info(f"Không có mã nào trong nhóm '{radar_view_tab}'.")
        else:
            st.info(
                "Chưa có cổ phiếu nào trong Radar. Hãy tick chọn các mã trong bảng xếp hạng ở trên và bấm **'⭐ Lưu Vào Radar'** để bắt đầu theo dõi thử lửa."
            )

        st.markdown("---")

        # 4. BIỂU ĐỒ SO KÈO TRỰC QUAN ĐA TẦNG
        st.markdown("### 4. 📈 Biểu Đồ So Kèo Trực Quan Đa Tầng (Stock vs VN-Index)")
        st.caption(
            f"Đối chiếu trực quan từng phiên giao dịch giữa **{selected_res_sym}** và **VN-Index**: "
            "Các dải màu đỏ thể hiện những phiên VN-Index giảm điểm để kiểm chứng phản ứng của cổ phiếu."
        )

        chart_sdf = load_stock_data(selected_res_sym, data_dir=Path(data_dir_input))
        if chart_sdf is not None and not chart_sdf.empty and vni_raw is not None and not vni_raw.empty:
            chart_sdf["date"] = pd.to_datetime(chart_sdf["date"]).dt.strftime("%Y-%m-%d")
            chart_vni = vni_raw.copy()
            chart_vni["date"] = pd.to_datetime(chart_vni["date"]).dt.strftime("%Y-%m-%d")

            if tab11_as_of_date:
                chart_sdf = chart_sdf[chart_sdf["date"] <= str(tab11_as_of_date)]
                chart_vni = chart_vni[chart_vni["date"] <= str(tab11_as_of_date)]

            # Lấy 45 phiên gần nhất
            chart_sdf = chart_sdf.tail(45).reset_index(drop=True)
            dates_universe = chart_sdf["date"].tolist()
            chart_vni = chart_vni[chart_vni["date"].isin(dates_universe)].reset_index(drop=True)

            chart_sdf["ma20"] = chart_sdf["close"].rolling(20, min_periods=5).mean()
            chart_vni["ma20"] = chart_vni["close"].rolling(20, min_periods=5).mean()

            fig_stack = make_subplots(
                rows=2,
                cols=1,
                shared_xaxes=True,
                vertical_spacing=0.08,
                subplot_titles=(
                    f"Cổ Phiếu {selected_res_sym} (Nến & MA20)",
                    "Chỉ Số Chung VN-Index (Nến & Dải Phiên Giảm Đỏ)",
                ),
                row_heights=[0.55, 0.45],
            )

            # Panel 1: Stock Candlestick
            fig_stack.add_trace(
                go.Candlestick(
                    x=chart_sdf["date"],
                    open=chart_sdf["open"],
                    high=chart_sdf["high"],
                    low=chart_sdf["low"],
                    close=chart_sdf["close"],
                    name=f"{selected_res_sym}",
                    increasing_line_color="#22c55e",
                    decreasing_line_color="#ef4444",
                ),
                row=1,
                col=1,
            )
            fig_stack.add_trace(
                go.Scatter(
                    x=chart_sdf["date"],
                    y=chart_sdf["ma20"],
                    mode="lines",
                    name=f"MA20 {selected_res_sym}",
                    line=dict(color="#f59e0b", width=1.5),
                ),
                row=1,
                col=1,
            )

            # Panel 2: VN-Index
            fig_stack.add_trace(
                go.Candlestick(
                    x=chart_vni["date"],
                    open=chart_vni["open"],
                    high=chart_vni["high"],
                    low=chart_vni["low"],
                    close=chart_vni["close"],
                    name="VN-Index",
                    increasing_line_color="#22c55e",
                    decreasing_line_color="#ef4444",
                ),
                row=2,
                col=1,
            )
            fig_stack.add_trace(
                go.Scatter(
                    x=chart_vni["date"],
                    y=chart_vni["ma20"],
                    mode="lines",
                    name="MA20 VNI",
                    line=dict(color="#3b82f6", width=1.5),
                ),
                row=2,
                col=1,
            )

            # Highlight các phiên VNI giảm điểm
            down_dates_set = set(vni_swing.get("down_dates", []))
            for d_str in dates_universe:
                if d_str in down_dates_set:
                    fig_stack.add_vrect(
                        x0=d_str,
                        x1=d_str,
                        fillcolor="rgba(239, 68, 68, 0.15)",
                        opacity=0.4,
                        layer="below",
                        line_width=1,
                        line_color="rgba(239, 68, 68, 0.3)",
                    )

            fig_stack.update_layout(
                height=650,
                xaxis_rangeslider_visible=False,
                xaxis2_rangeslider_visible=False,
                margin=dict(l=40, r=40, t=40, b=30),
                legend=dict(
                    orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
                ),
                template="plotly_dark",
            )

            st.plotly_chart(fig_stack, use_container_width=True)
        else:
            st.warning(f"Không thể tải dữ liệu để so kèo biểu đồ {selected_res_sym} và VN-Index.")

    # ==========================================================================
    # SUB-TAB 6 (BƯỚC 2): TỔNG HỢP HỘI TỤ ĐA BỘ LỌC (CONFLUENCE MATRIX)
    # ==========================================================================
    with tab_confluence:
        st.markdown("### 🧩 Tổng Hợp Hội Tụ Đa Bộ Lọc (Confluence Matrix)")
        st.caption(
            "Tự động hợp nhất kết quả từ 5 bộ lọc ở Bước 2 (DK, VSA, TD, NN, MA) và/hoặc file CSV tải lên "
            "để tìm ra các cổ phiếu hội tụ nhiều tín hiệu nhất đồng thời loại bỏ mã dính Veto Flags."
        )

        # 1. Nguồn dữ liệu từ st.session_state của 5 Sub-tab Bước 2
        session_sources: Dict[str, Optional[pd.DataFrame]] = {
            "DK": st.session_state.get("resilient_scan_df"),
            "VSA": st.session_state.get("screener_results"),
            "TD": st.session_state.get("early_reversal_results"),
            "NN": st.session_state.get("weekly_flow_results"),
            "MA": st.session_state.get("ma100_200_results"),
        }

        m_cols = st.columns(5)
        for idx, src_code in enumerate(["DK", "VSA", "TD", "NN", "MA"]):
            df_src = session_sources.get(src_code)
            cnt_src = len(df_src) if isinstance(df_src, pd.DataFrame) and not df_src.empty else 0
            with m_cols[idx]:
                st.metric(
                    label=f"{src_code} ({SOURCE_LABELS.get(src_code, src_code)})",
                    value=f"{cnt_src} mã",
                )

        # Fallback: cho phép kéo-thả nhiều file .csv đã xuất từ Bước 2
        with st.expander("📂 Kéo-thả nhiều file .CSV đã xuất từ Bước 2 (Tùy chọn / Fallback)", expanded=False):
            uploaded_csvs = st.file_uploader(
                "Chọn hoặc kéo-thả 1 hay nhiều file .csv (ví dụ: Đề kháng, VSA, Tạo đáy, Khối ngoại, MA100/200):",
                type=["csv"],
                accept_multiple_files=True,
                key="confluence_csv_uploader",
            )
            if uploaded_csvs:
                for up_file in uploaded_csvs:
                    df_up = None
                    for enc in ("utf-8-sig", "utf-8", "cp1258", "latin1"):
                        try:
                            up_file.seek(0)
                            df_up = pd.read_csv(up_file, encoding=enc)
                            break
                        except Exception:
                            continue
                    if df_up is not None and not df_up.empty:
                        inferred_key = infer_source_from_filename(up_file.name)
                        session_sources[inferred_key] = df_up
                st.success(f"✅ Đã nạp thêm {len(uploaded_csvs)} file CSV vào ma trận hội tụ.")

        # 2. Gộp & chấm điểm hội tụ
        raw_matrix_df = build_confluence_matrix(session_sources)
        if raw_matrix_df.empty:
            st.info(
                "💡 Chưa có dữ liệu từ các bộ lọc Bước 2. Hãy chạy ít nhất 1 bộ lọc ở các Sub-tab trước "
                "(Đề Kháng, VSA - VCP, Tạo Đáy Trước, NN Mua Ròng, MA100 & MA200) hoặc kéo-thả file `.csv` ở trên."
            )
        else:
            max_sources_avail = max(1, int(raw_matrix_df["Hội tụ"].max()))
            default_min_match = min(2, max_sources_avail)

            # 3. Bộ lọc loại trừ (Veto Flags) ngay trên giao diện
            f_c1, f_c2, f_c3, f_c4 = st.columns(4)
            with f_c1:
                min_match_val = st.slider(
                    "Số bảng khớp tối thiểu:",
                    min_value=1,
                    max_value=max(2, max_sources_avail),
                    value=default_min_match,
                    step=1,
                    key="conf_min_matches",
                )
            with f_c2:
                min_price_val = st.number_input(
                    "Giá tối thiểu (nghìn đ):",
                    min_value=0.0,
                    value=5.0,
                    step=0.5,
                    key="conf_min_price",
                )
            with f_c3:
                min_gtgd_val = st.number_input(
                    "GTGD 20P tối thiểu (Tỷ):",
                    min_value=0.0,
                    value=3.0,
                    step=0.5,
                    key="conf_min_gtgd",
                )
            with f_c4:
                st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)
                hide_warn_val = st.checkbox(
                    "Ẩn mã dính cảnh báo",
                    value=True,
                    key="conf_hide_warnings",
                    help="Ẩn các mã bị gắn cờ: Xả (<= -3%), Phân kỳ Âm CVD, Nến cảnh báo (UT/EVR-D/ND/BC), Thanh khoản mỏng (< 3 tỷ), Penny (< 5k).",
                )

            filtered_matrix_df = filter_confluence_matrix(
                raw_matrix_df,
                min_matches=min_match_val,
                min_price=min_price_val,
                min_gtgd=min_gtgd_val,
                hide_warnings=hide_warn_val,
            )
            st.session_state["confluence_results_df"] = filtered_matrix_df
            _update_leader_pool("confluence", filtered_matrix_df)

            veto_count = int((raw_matrix_df["Cảnh báo"] != "Đạt chuẩn").sum())
            st.markdown(
                f"📊 Tổng hợp **{len(raw_matrix_df)}** mã duy nhất | "
                f"Sau bộ lọc còn **{len(filtered_matrix_df)}** mã đạt chuẩn "
                f"*(đã phát hiện `{veto_count}` mã có cờ cảnh báo Veto)*."
            )

            if filtered_matrix_df.empty:
                st.warning("Không có mã nào thỏa mãn điều kiện lọc hiện tại. Hãy giảm 'Số bảng khớp tối thiểu' hoặc bỏ chọn 'Ẩn mã dính cảnh báo'.")
            else:
                editor_conf_df = filtered_matrix_df.copy()
                editor_conf_df.insert(0, "Chọn", True)

                col_cfg = {
                    "Chọn": st.column_config.CheckboxColumn("Chọn", default=True, width="small"),
                    "Mã CK": st.column_config.TextColumn("Mã CK", width="small"),
                    "Hội tụ": st.column_config.NumberColumn("Hội tụ", format="%d", width="small"),
                    "Tỷ lệ": st.column_config.TextColumn("Tỷ lệ", width="small"),
                    "Giá": st.column_config.NumberColumn("Giá", format="%.2f"),
                    "% Ngày": st.column_config.NumberColumn("% Ngày", format="%+.2f%%"),
                    "GTGD 20P (Tỷ)": st.column_config.NumberColumn("GTGD 20P (Tỷ)", format="%.2f"),
                    "Vol Ratio": st.column_config.NumberColumn("Vol Ratio", format="%.2fx"),
                    "Mansfield RS": st.column_config.NumberColumn("Mansfield RS", format="%+.2f"),
                    "Cách 52W (%)": st.column_config.NumberColumn("Cách 52W (%)", format="%.2f%%"),
                    "Điểm HT": st.column_config.NumberColumn("Điểm HT", format="%.1f"),
                    "Đáy trước (P)": st.column_config.NumberColumn("Đáy trước (P)", format="%d"),
                }

                edited_conf_df = st.data_editor(
                    editor_conf_df,
                    column_config=col_cfg,
                    use_container_width=True,
                    hide_index=True,
                    num_rows="fixed",
                    key="confluence_matrix_editor",
                )

                selected_conf_syms = (
                    edited_conf_df.loc[edited_conf_df["Chọn"] == True, "Mã CK"]
                    .dropna()
                    .astype(str)
                    .tolist()
                )
                copy_syms_list = selected_conf_syms if selected_conf_syms else filtered_matrix_df["Mã CK"].tolist()

                act_c1, act_c2 = st.columns([1.4, 1.4])
                with act_c1:
                    if st.button(
                        f"⭐ Thêm {len(selected_conf_syms)} mã vào Watchlist",
                        type="primary",
                        disabled=len(selected_conf_syms) == 0,
                        use_container_width=True,
                        key="btn_conf_add_watchlist",
                    ):
                        added_ok = 0
                        for sym_w in selected_conf_syms:
                            if add_to_watchlist(sym_w):
                                added_ok += 1
                        st.success(f"✅ Đã thêm {added_ok} mã vào Watchlist ({', '.join(selected_conf_syms[:10])}{'...' if len(selected_conf_syms) > 10 else ''})!")
                with act_c2:
                    csv_bytes = filtered_matrix_df.to_csv(index=False).encode("utf-8-sig")
                    st.download_button(
                        "📄 Tải Bảng Hội Tụ (.CSV)",
                        data=csv_bytes,
                        file_name=f"Confluence_Matrix_{dt.date.today().strftime('%Y-%m-%d')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                        key="btn_conf_download_csv",
                    )

                st.markdown("**📋 Danh sách mã copy nhanh sang Batch Multi-Agent (Bước 3):**")
                st.code(", ".join(copy_syms_list), language=None)




if __name__ == "__main__":
    main()

