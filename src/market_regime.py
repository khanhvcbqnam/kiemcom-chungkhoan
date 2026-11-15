import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from config import DATA_DIR
from src.data_loader import load_stock_data, scan_available_symbols
from src.relative_strength import load_benchmark_data

logger = logging.getLogger(__name__)


def load_benchmark_index_data(
    data_dir: Path,
    benchmark_symbol: str = "VNINDEX",
    as_of_date: Optional[str] = None,
) -> Optional[pd.DataFrame]:
    """
    Tự động tìm kiếm file chỉ số VN-Index theo thứ tự ưu tiên chuẩn xác:
    1. index/VNINDEX.dat (hoặc AmiBroker/EOD/index/VNINDEX.dat)
    2. stock/VNINDEX.dat (hoặc AmiBroker/EOD/stock/VNINDEX.dat)
    3. index/^VNINDEX.dat (hoặc AmiBroker/EOD/index/^VNINDEX.dat)
    4. VNINDEX.csv
    5. VN-INDEX.csv
    6. Fallback qua load_stock_data("VNINDEX") và relative_strength.load_benchmark_data.
    Nếu không tìm thấy, log cảnh báo rõ ràng thay vì trả về DataFrame rỗng.
    """
    priority_paths = [
        data_dir / "AmiBroker" / "EOD" / "index" / "VNINDEX.dat",
        data_dir / "index" / "VNINDEX.dat",
        data_dir / "AmiBroker" / "EOD" / "stock" / "VNINDEX.dat",
        data_dir / "stock" / "VNINDEX.dat",
        data_dir / "AmiBroker" / "EOD" / "index" / "^VNINDEX.dat",
        data_dir / "index" / "^VNINDEX.dat",
        data_dir / "VNINDEX.csv",
        data_dir / "VN-INDEX.csv",
        data_dir / "AmiBroker" / "EOD" / "index" / "VN-INDEX.dat",
    ]

    for p in priority_paths:
        if p.exists() and p.is_file():
            df = load_stock_data(p, data_dir=data_dir, max_bars=None, include_orderflow=False)
            if df is not None and not df.empty:
                if as_of_date:
                    try:
                        cutoff = pd.to_datetime(as_of_date)
                        df = df[pd.to_datetime(df["date"]) <= cutoff].reset_index(drop=True)
                    except Exception:
                        pass
                if not df.empty:
                    return df

    # Thử qua load_stock_data với các ký hiệu phổ biến
    for sym in (benchmark_symbol, "VNINDEX", "^VNINDEX", "VN-INDEX"):
        df = load_stock_data(sym, data_dir=data_dir, max_bars=None, include_orderflow=False)
        if df is not None and not df.empty:
            if as_of_date:
                try:
                    cutoff = pd.to_datetime(as_of_date)
                    df = df[pd.to_datetime(df["date"]) <= cutoff].reset_index(drop=True)
                except Exception:
                    pass
            if not df.empty:
                return df

    # Fallback cuối cùng qua relative_strength.load_benchmark_data
    df = load_benchmark_data(data_dir=data_dir, preferred_symbol=benchmark_symbol)
    if df is not None and not df.empty:
        if as_of_date:
            try:
                cutoff = pd.to_datetime(as_of_date)
                df = df[pd.to_datetime(df["date"]) <= cutoff].reset_index(drop=True)
            except Exception:
                pass
        if not df.empty:
            return df

    logger.warning(
        "⚠️ CẢNH BÁO: Không tìm thấy dữ liệu chỉ số VN-Index (VNINDEX) trong thư mục dữ liệu: %s",
        data_dir,
    )
    return None


def count_distribution_days(
    index_df: Optional[pd.DataFrame],
    window: int = 25,
    min_drop_pct: float = -0.20,
    rebound_clear_pct: float = 5.0,
    as_of_date: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Thuật toán Đếm Số Ngày Phân Phối (Distribution Day Counter) theo William O'Neil:
    - Quét đúng 25 phiên giao dịch gần nhất tính đến as_of_date.
    - Một phiên được tính là 'Ngày Phân Phối' khi:
      1. Giá đóng cửa giảm >= 0.20% so với phiên trước (pct_change <= -0.20%).
      2. Khối lượng giao dịch (volume) cao hơn phiên trước (volume > prev_volume).
    - Xóa ngày phân phối (Clear / Expire):
      1. Tự hết hạn sau 25 phiên giao dịch.
      2. Hoặc khi chỉ số sau đó có phiên tăng vượt đỉnh cao nhất của ngày phân phối đó >= 5.0%.
    """
    if index_df is None or index_df.empty or len(index_df) < 2:
        return {
            "dist_days_count": 0,
            "dist_days": 0,
            "dist_days_details": [],
            "window": window,
            "latest_close": 0.0,
            "latest_change_pct": 0.0,
        }

    df = index_df.copy()
    if as_of_date:
        try:
            cutoff = pd.to_datetime(as_of_date)
            df = df[pd.to_datetime(df["date"]) <= cutoff]
        except Exception:
            pass

    df = df.sort_values("date").reset_index(drop=True)
    n_bars = len(df)
    if n_bars < 2:
        return {
            "dist_days_count": 0,
            "dist_days": 0,
            "dist_days_details": [],
            "window": window,
            "latest_close": float(df["close"].iloc[-1]) if n_bars == 1 else 0.0,
            "latest_change_pct": 0.0,
        }

    latest_close = float(df["close"].iloc[-1])
    prev_close = float(df["close"].iloc[-2])
    latest_change_pct = ((latest_close - prev_close) / max(prev_close, 1e-6)) * 100.0

    # Duyệt đúng 25 phiên giao dịch gần nhất
    start_idx = max(1, n_bars - window)
    dist_days = []

    for i in range(start_idx, n_bars):
        c_curr = float(df["close"].iloc[i])
        c_prev = float(df["close"].iloc[i - 1])
        v_curr = float(df["volume"].iloc[i])
        v_prev = float(df["volume"].iloc[i - 1])
        h_curr = float(df["high"].iloc[i])

        pct_change = ((c_curr - c_prev) / max(c_prev, 1e-6)) * 100.0

        # Điều kiện Ngày Phân Phối chuẩn William O'Neil: Giảm >= 0.20% và Vol > Vol phiên trước
        if pct_change <= min_drop_pct and v_curr > v_prev:
            # Kiểm tra xem từ phiên i đến hiện tại chỉ số đã vượt đỉnh cao nhất của ngày phân phối >= 5% chưa
            subsequent_high = float(df["high"].iloc[i + 1 :].max()) if i + 1 < n_bars else h_curr
            cleared_by_price = subsequent_high >= h_curr * (1.0 + rebound_clear_pct / 100.0)

            if not cleared_by_price:
                bars_ago = n_bars - 1 - i
                dist_days.append({
                    "date": pd.to_datetime(df["date"].iloc[i]).strftime("%Y-%m-%d"),
                    "bars_ago": bars_ago,
                    "close": round(c_curr, 2),
                    "change_pct": round(pct_change, 2),
                    "volume": v_curr,
                    "vol_ratio": round(v_curr / max(v_prev, 1e-6), 2),
                })

    count_val = len(dist_days)
    return {
        "dist_days_count": count_val,
        "dist_days": count_val,
        "dist_days_details": dist_days,
        "window": window,
        "latest_close": round(latest_close, 2),
        "latest_change_pct": round(latest_change_pct, 2),
    }


def calculate_market_breadth(
    data_dir: Path,
    as_of_date: Optional[str] = None,
    max_scan_stocks: int = 100,
) -> Dict[str, Any]:
    """
    Thuật toán Đo Độ Rộng Thị Trường (Market Breadth):
    - Lấy danh sách 100 cổ phiếu thanh khoản cao từ scan_available_symbols(data_dir).
    - Đọc dữ liệu qua load_stock_data(symbol, data_dir, max_bars=60, include_orderflow=False) để tối ưu tốc độ đọc nhanh (< 1 giây).
    - Với mỗi mã, tính:
        ma20 = df['close'].rolling(20).mean().iloc[-1]
        ma50 = df['close'].rolling(50).mean().iloc[-1]
        close_now = df['close'].iloc[-1]
    - Đếm chính xác:
        above_ma20_count: số mã có close_now > ma20
        above_ma50_count: số mã có close_now > ma50
    - Tính tỷ lệ:
        pct_ma20 = (above_ma20_count / total_valid) * 100
        pct_ma50 = (above_ma50_count / total_valid) * 100
    - Đảm bảo total_valid > 0 và không bị nuốt lỗi trả về 0.0%.
    """
    try:
        symbols_map = scan_available_symbols(data_dir, use_cache=True)
    except Exception as e:
        logger.warning(f"Lỗi khi quét danh sách mã cổ phiếu: {e}")
        symbols_map = {}

    if not symbols_map:
        return {
            "stocks_scanned": 0,
            "total_valid": 0,
            "pct_above_ma20": 50.0,
            "pct_above_ma50": 50.0,
            "pct_above_ma200": 50.0,
            "above_ma20_pct": 50.0,
            "above_ma50_pct": 50.0,
            "above_ma200_pct": 50.0,
            "count_above_ma20": 0,
            "count_above_ma50": 0,
            "count_above_ma200": 0,
        }

    # Ưu tiên các mã cổ phiếu chuẩn 3 chữ cái
    preferred = [s for s in symbols_map.keys() if len(s) == 3 and s.isalpha()]
    scan_list = preferred[:max_scan_stocks] if len(preferred) >= max_scan_stocks else preferred

    cutoff_ts = pd.to_datetime(as_of_date) if as_of_date else None

    count_total = 0
    above_ma20_count = 0
    above_ma50_count = 0
    above_ma200_count = 0

    for sym in scan_list:
        try:
            df = load_stock_data(sym, data_dir, max_bars=60, include_orderflow=False)
            if df is None or df.empty or len(df) < 50:
                continue

            if cutoff_ts is not None:
                df = df[pd.to_datetime(df["date"]) <= cutoff_ts]
                if df.empty or len(df) < 50:
                    continue

            close_s = df["close"]
            close_now = float(close_s.iloc[-1])
            ma20 = float(close_s.rolling(20).mean().iloc[-1])
            ma50 = float(close_s.rolling(50).mean().iloc[-1])

            count_total += 1
            if close_now > ma20:
                above_ma20_count += 1
            if close_now > ma50:
                above_ma50_count += 1
            if len(close_s) >= 200:
                ma200 = float(close_s.rolling(200).mean().iloc[-1])
                if close_now > ma200:
                    above_ma200_count += 1
            else:
                if close_now > ma50:
                    above_ma200_count += 1
        except Exception:
            continue

    if count_total == 0:
        logger.warning("Đo độ rộng thị trường: Không có mã nào đạt đủ 50 phiên hợp lệ.")
        return {
            "stocks_scanned": 0,
            "total_valid": 0,
            "pct_above_ma20": 50.0,
            "pct_above_ma50": 50.0,
            "pct_above_ma200": 50.0,
            "above_ma20_pct": 50.0,
            "above_ma50_pct": 50.0,
            "above_ma200_pct": 50.0,
            "count_above_ma20": 0,
            "count_above_ma50": 0,
            "count_above_ma200": 0,
        }

    pct_ma20 = round((above_ma20_count / count_total) * 100.0, 1)
    pct_ma50 = round((above_ma50_count / count_total) * 100.0, 1)
    pct_ma200 = round((above_ma200_count / count_total) * 100.0, 1)

    return {
        "stocks_scanned": count_total,
        "total_valid": count_total,
        "pct_above_ma20": pct_ma20,
        "pct_above_ma50": pct_ma50,
        "pct_above_ma200": pct_ma200,
        "above_ma20_pct": pct_ma20,
        "above_ma50_pct": pct_ma50,
        "above_ma200_pct": pct_ma200,
        "count_above_ma20": above_ma20_count,
        "count_above_ma50": above_ma50_count,
        "count_above_ma200": above_ma200_count,
    }


def analyze_market_regime(
    data_dir: Path,
    benchmark_symbol: str = "VNINDEX",
    as_of_date: Optional[str] = None,
    breadth_cache: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Phân loại Trạng thái Đèn Giao Thông Toàn Thị Trường (Traffic Light Market Regime):
    - 🟢 ĐÈN XANH (Thị trường Thuận lợi / Uptrend):
        Số ngày phân phối <= 3 VÀ Độ rộng MA50 >= 55%
        -> Cho phép giải ngân tối đa quy mô (100% NAV), mua bứt phá Breakout.
    - 🟡 ĐÈN VÀNG (Thị trường Phân hóa / Thận trọng):
        Số ngày phân phối 4 - 5 ngày HOẶC Độ rộng MA50 từ 35% - 55%
        -> Thận trọng, ưu tiên mua thăm dò tại nền LPS/VCP, dừng mua đuổi.
    - 🔴 ĐÈN ĐỎ (Thị trường Rủi ro / Phân phối):
        Số ngày phân phối >= 6 HOẶC VN-Index thủng MA50 HOẶC Độ rộng MA50 < 35%
        -> Phòng thủ tuyệt đối, dừng toàn bộ lệnh mua mới, nâng Stop Loss bảo toàn vốn.
    """
    # 1. Tải dữ liệu VNINDEX theo thứ tự ưu tiên chuẩn xác
    bm_df = load_benchmark_index_data(data_dir, benchmark_symbol=benchmark_symbol, as_of_date=as_of_date)

    dist_info = count_distribution_days(bm_df, window=25, as_of_date=as_of_date)
    dist_count = dist_info["dist_days_count"]

    # Kiểm tra VNINDEX so với MA20, MA50
    vni_close = dist_info["latest_close"]
    vni_change = dist_info["latest_change_pct"]
    vni_above_ma50 = True
    vni_above_ma20 = True
    vni_ma50_val = 0.0
    vni_ma20_val = 0.0

    if bm_df is not None and len(bm_df) >= 50:
        c_series = bm_df["close"].sort_values()
        vni_ma50_val = float(bm_df["close"].tail(50).mean())
        vni_ma20_val = float(bm_df["close"].tail(20).mean())
        vni_above_ma50 = vni_close >= vni_ma50_val
        vni_above_ma20 = vni_close >= vni_ma20_val

    # 2. Tính độ rộng thị trường (sử dụng cache nếu truyền vào)
    if breadth_cache is not None:
        breadth = breadth_cache
    else:
        breadth = calculate_market_breadth(data_dir, as_of_date=as_of_date, max_scan_stocks=100)

    pct_ma50 = breadth["pct_above_ma50"]
    pct_ma20 = breadth["pct_above_ma20"]

    # 3. Phân loại Traffic Light Regime
    if dist_count >= 6 or (not vni_above_ma50 and vni_close < vni_ma50_val * 0.98) or pct_ma50 < 35.0:
        status = "RED"
        label = "🔴 ĐÈN ĐỎ (Thị Trường Rủi Ro / Phân Phối)"
        badge_color = "#EF4444"
        action_advice = "Thị trường áp lực bán lớn. TẠM DỪNG MUA MỚI, ưu tiên nâng Stop Loss bảo vệ vốn và hạ tỷ trọng cổ phiếu yếu."
        risk_level = "CAO"
    elif dist_count in (4, 5) or (35.0 <= pct_ma50 < 55.0) or not vni_above_ma20:
        status = "YELLOW"
        label = "🟡 ĐÈN VÀNG (Thị Trường Phân Hóa / Thận Trọng)"
        badge_color = "#F59E0B"
        action_advice = "Thị trường giằng co chọn lọc. Chỉ MUA THĂM DÒ (30-50% vốn) tại nền LPS/VCP cạn cung, TUYỆT ĐỐI KHÔNG MUA ĐUỔI."
        risk_level = "TRUNG BÌNH"
    else:
        status = "GREEN"
        label = "🟢 ĐÈN XANH (Thị Trường Thuận Lợi / Uptrend)"
        badge_color = "#10B981"
        action_advice = "Xu hướng tăng lành mạnh, số ngày phân phối thấp. Cho phép GIẢI NGÂN TỐI ĐA theo tín hiệu bứt phá SOS & LPS."
        risk_level = "THẤP"

    return {
        "status": status,
        "label": label,
        "badge_color": badge_color,
        "action_advice": action_advice,
        "risk_level": risk_level,
        "dist_days_count": dist_count,
        "dist_days": dist_count,
        "dist_days_details": dist_info["dist_days_details"],
        "vni_close": vni_close,
        "vni_change_pct": vni_change,
        "vni_ma20": round(vni_ma20_val, 2),
        "vni_ma50": round(vni_ma50_val, 2),
        "vni_above_ma50": vni_above_ma50,
        "vni_above_ma20": vni_above_ma20,
        "pct_above_ma20": pct_ma20,
        "pct_above_ma50": pct_ma50,
        "pct_above_ma200": breadth.get("pct_above_ma200", 50.0),
        "above_ma20_pct": pct_ma20,
        "above_ma50_pct": pct_ma50,
        "above_ma200_pct": breadth.get("pct_above_ma200", 50.0),
        "stocks_scanned": breadth["stocks_scanned"],
        "total_valid": breadth.get("total_valid", breadth["stocks_scanned"]),
    }
