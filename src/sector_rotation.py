from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from config import DATA_DIR
from src.data_loader import load_stock_data, scan_available_symbols
from src.relative_strength import calculate_mansfield_rs, load_benchmark_data

# Danh mục phân loại ngành chuẩn theo cấu trúc thị trường chứng khoán Việt Nam (ICB)
SECTOR_MAPPING: Dict[str, List[str]] = {
    "Ngân Hàng": [
        "VCB", "BID", "CTG", "MBB", "TCB", "ACB", "VPB", "HDB", "STB", "VIB",
        "SHB", "LPB", "TPB", "MSB", "OCB", "SSB", "NAB", "EIB", "ABB", "BAB",
    ],
    "Chứng Khoán": [
        "SSI", "VND", "VCI", "HCM", "SHS", "MBS", "FTS", "BSI", "CTS", "AGR",
        "VIX", "ORS", "BVS", "PSI", "TVS", "WSS", "EVS", "APG",
    ],
    "Thép & Vật Liệu": [
        "HPG", "HSG", "NKG", "VGS", "TLH", "SMC", "POM", "TVN", "TIS",
        "HT1", "BCC", "VGC",
    ],
    "Bất Động Sản Dân Dụng": [
        "VHM", "NVL", "PDR", "DIG", "DXG", "KDH", "NLG", "CEO", "HDG", "HDC",
        "DXS", "TCH", "SCR", "KHG", "NHA", "DRH", "QCG", "VRE",
    ],
    "Bất Động Sản Khu Công Nghiệp": [
        "KBC", "IDC", "SZC", "VGC", "BCM", "LHG", "D2D", "TIP", "NTC", "PHR", "GVR",
    ],
    "Dầu Khí & Năng Lượng": [
        "GAS", "PVD", "PVS", "PVT", "BSR", "PLX", "POW", "GEG", "PC1", "REE",
        "HDG", "NT2", "QTP", "HND", "PVC", "PVP",
    ],
    "Bán Lẻ & Tiêu Dùng": [
        "MWG", "FRT", "DGW", "PNJ", "MSN", "VNM", "SAB", "KDC", "MCH", "QNS", "HNG", "HAG",
    ],
    "Công Nghệ & Viễn Thông": [
        "FPT", "CTR", "VGI", "FOX", "ELC", "CMG", "SAM", "ITD",
    ],
    "Hóa Chất & Phân Bón": [
        "DGC", "DCM", "DPM", "BFC", "CSV", "LAS", "DDV", "GVR",
    ],
    "Xây Dựng & Đầu Tư Công": [
        "VCG", "HHV", "C4G", "FCN", "LCG", "CTD", "HBC", "CIENCO4", "DPG", "KND",
    ],
    "Thủy Sản & Nông Nghiệp": [
        "VHC", "ANV", "IDI", "FMC", "CMX", "BAF", "DBC", "HAG", "PAN", "TAR", "LTG",
    ],
    "Dệt May & Da Giày": [
        "TNG", "MSH", "STK", "VGT", "GIL", "TCM",
    ],
    "Cảng Biển & Vận Tải": [
        "GMD", "HAH", "VOS", "PVT", "VTO", "VIP", "DXP", "PHP", "SGP",
    ],
}


def get_all_sectors() -> List[str]:
    """Trả về danh sách tất cả các nhóm ngành hỗ trợ."""
    return list(SECTOR_MAPPING.keys())


def calculate_sector_breadth_and_rs(
    data_dir: Path,
    benchmark_symbol: str = "VNINDEX",
    as_of_date: Optional[str] = None,
    lookback_bars: int = 120,
) -> pd.DataFrame:
    """
    Tính toán chỉ số Sức mạnh Tương đối (Mansfield RS) và Độ rộng (Market Breadth)
    cho từng nhóm ngành.

    Định nghĩa 4 góc phần tư RRG (Relative Rotation Graph):
    - RS-Ratio: Mansfield RS hiện tại so với VN-Index.
    - RS-Momentum: Độ dốc / Gia tốc biến thiên của RS trong 5-10 phiên gần nhất.
    
    Phân loại trạng thái (RRG Phase):
    - 🟢 DẪN DẮT (Leading): RS-Ratio > 0 VÀ RS-Momentum > 0
    - 🟡 SUY YẾU (Weakening): RS-Ratio > 0 VÀ RS-Momentum <= 0
    - 🔴 TỤT HẬU (Lagging): RS-Ratio <= 0 VÀ RS-Momentum <= 0
    - 🔵 CẢI THIỆN (Improving): RS-Ratio <= 0 VÀ RS-Momentum > 0
    """
    bm_df = load_benchmark_data(data_dir, benchmark_symbol)
    cutoff_ts = pd.to_datetime(as_of_date) if as_of_date else None
    if bm_df is not None and cutoff_ts is not None:
        bm_df = bm_df[pd.to_datetime(bm_df["date"]) <= cutoff_ts]

    sector_results = []

    for sector_name, sym_list in SECTOR_MAPPING.items():
        loaded_stocks = []
        rs_list = []
        rs_slope_list = []
        above_ma20_cnt = 0
        above_ma50_cnt = 0
        vsa_signals_cnt = 0

        for sym in sym_list:
            df = load_stock_data(sym, data_dir, max_bars=lookback_bars, include_orderflow=False)
            if df is None or df.empty or len(df) < 30:
                continue

            if cutoff_ts is not None:
                df = df[pd.to_datetime(df["date"]) <= cutoff_ts]
                if df.empty or len(df) < 30:
                    continue

            df_rs = calculate_mansfield_rs(df, bm_df, sma_period=50)
            if df_rs.empty:
                continue

            last_r = df_rs.iloc[-1]
            curr_c = float(last_r["close"])
            ma20 = float(df_rs["close"].tail(20).mean())
            ma50 = float(df_rs["close"].tail(50).mean())

            rs_val = float(last_r.get("mansfield_rs", 0.0))
            # Độ dốc RS trong 5 phiên
            if len(df_rs) >= 6:
                rs_prev5 = float(df_rs["mansfield_rs"].iloc[-6])
                rs_slope = (rs_val - rs_prev5)
            else:
                rs_slope = 0.0

            loaded_stocks.append(sym)
            rs_list.append(rs_val)
            rs_slope_list.append(rs_slope)

            if curr_c > ma20:
                above_ma20_cnt += 1
            if curr_c > ma50:
                above_ma50_cnt += 1

        n_valid = len(loaded_stocks)
        if n_valid == 0:
            continue

        avg_rs = float(np.mean(rs_list))
        avg_rs_slope = float(np.mean(rs_slope_list))
        pct_ma20 = round((above_ma20_cnt / n_valid) * 100.0, 1)
        pct_ma50 = round((above_ma50_cnt / n_valid) * 100.0, 1)

        # Phân loại RRG Phase
        if avg_rs > 0 and avg_rs_slope >= 0:
            phase = "Dẫn Dắt (Leading)"
            phase_badge = "🟢 DẪN DẮT (Leading)"
            phase_color = "#10B981"
            action_guide = "Ngành khỏe nhất, dòng tiền lớn gia tăng. TẬP TRUNG GIẢI NGÂN CHÍNH."
        elif avg_rs > 0 and avg_rs_slope < 0:
            phase = "Suy Yếu (Weakening)"
            phase_badge = "🟡 SUY YẾU (Weakening)"
            phase_color = "#F59E0B"
            action_guide = "Đà tăng chững lại, có hiện tượng chốt lời. KHÔNG MUA ĐUỔI, CANH CHỐT LỜI DẦN."
        elif avg_rs <= 0 and avg_rs_slope >= 0:
            phase = "Cải Thiện (Improving)"
            phase_badge = "🔵 CẢI THIỆN (Improving)"
            phase_color = "#0284C7"
            action_guide = "Vừa tạo đáy xong, dòng tiền bắt đầu mồi vào. THEO DÕI CANH MUA SỚM TẠI NỀN."
        else:
            phase = "Tụt Hậu (Lagging)"
            phase_badge = "🔴 TỤT HẬU (Lagging)"
            phase_color = "#EF4444"
            action_guide = "Yếu hơn VN-Index, dòng tiền bị rút lui. TẠM TRÁNH XA, KHÔNG BẮT ĐÁY."

        # Xếp hạng tổng hợp Flow Score
        # Kết hợp RS + Độ dốc RS + Tỷ lệ trên MA50
        flow_score = avg_rs * 2.0 + avg_rs_slope * 1.5 + (pct_ma50 - 50.0) * 0.5

        sector_results.append({
            "Nhóm Ngành": sector_name,
            "Trạng Thái RRG": phase_badge,
            "Pha RRG": phase,
            "Mã Màu": phase_color,
            "RS-Ratio (%)": round(avg_rs, 2),
            "RS-Momentum": round(avg_rs_slope, 2),
            "% Trên MA50": pct_ma50,
            "% Trên MA20": pct_ma20,
            "Số Mã Quét": n_valid,
            "Các Mã Tiêu Biểu": ", ".join(loaded_stocks[:6]),
            "Khuyến Nghị Tác Chiến": action_guide,
            "_flow_score": round(flow_score, 2),
        })

    if not sector_results:
        return pd.DataFrame()

    df_out = pd.DataFrame(sector_results)
    # Sắp xếp: Ưu tiên Leading -> Improving -> Weakening -> Lagging, sau đó theo Flow Score giảm dần
    prio_map = {
        "Dẫn Dắt (Leading)": 1,
        "Cải Thiện (Improving)": 2,
        "Suy Yếu (Weakening)": 3,
        "Tụt Hậu (Lagging)": 4,
    }
    df_out["_prio"] = df_out["Pha RRG"].map(prio_map)
    df_out = df_out.sort_values(by=["_prio", "_flow_score"], ascending=[True, False]).reset_index(drop=True)
    return df_out


def get_sector_top_stocks(
    sector_name: str,
    data_dir: Path,
    as_of_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    Trích xuất danh sách các cổ phiếu trong 1 nhóm ngành được chọn,
    kèm giá, % thay đổi, tín hiệu VSA và Mansfield RS để người dùng bấm chọn mua.
    """
    sym_list = SECTOR_MAPPING.get(sector_name, [])
    if not sym_list:
        return pd.DataFrame()

    bm_df = load_benchmark_data(data_dir, "VNINDEX")
    cutoff_ts = pd.to_datetime(as_of_date) if as_of_date else None
    if bm_df is not None and cutoff_ts is not None:
        bm_df = bm_df[pd.to_datetime(bm_df["date"]) <= cutoff_ts]

    stock_rows = []
    for sym in sym_list:
        df = load_stock_data(sym, data_dir, max_bars=100, include_orderflow=False)
        if df is None or df.empty or len(df) < 25:
            continue

        if cutoff_ts is not None:
            df = df[pd.to_datetime(df["date"]) <= cutoff_ts]
            if df.empty or len(df) < 25:
                continue

        df_rs = calculate_mansfield_rs(df, bm_df, sma_period=50)
        from src.vsa_engine import analyze_vsa
        df_vsa = analyze_vsa(df_rs)

        last_r = df_vsa.iloc[-1]
        prev_r = df_vsa.iloc[-2] if len(df_vsa) > 1 else last_r
        c_now = float(last_r["close"])
        c_prev = float(prev_r["close"])
        chg_pct = ((c_now - c_prev) / max(c_prev, 1e-6)) * 100.0

        # Tín hiệu VSA 3 phiên
        recent_3 = df_vsa.tail(3)
        sig_rows = recent_3[recent_3["vsa_signal"] != ""]
        vsa_label = str(sig_rows.iloc[-1]["vsa_signal"]) if not sig_rows.empty else "—"

        stock_rows.append({
            "Mã CK": sym,
            "Giá Hiện Tại": round(c_now, 2),
            "% Thay Đổi": round(chg_pct, 2),
            "Khối Lượng": int(last_r["volume"]),
            "Mansfield RS": round(float(last_r.get("mansfield_rs", 0.0)), 2),
            "Tín Hiệu VSA (3P)": vsa_label,
            "Close Pos": round(float(last_r.get("close_pos", 0.5)), 2),
            "Vol Ratio": round(float(last_r.get("vol_ratio", 1.0)), 2),
        })

    if not stock_rows:
        return pd.DataFrame()

    df_res = pd.DataFrame(stock_rows)
    df_res = df_res.sort_values(by=["Mansfield RS", "Khối Lượng"], ascending=[False, False]).reset_index(drop=True)
    return df_res


def get_top_leaders_across_leading_sectors(
    data_dir: Path,
    as_of_date: Optional[str] = None,
    top_n_sectors: int = 3,
    top_n_stocks_per_sector: int = 3,
    min_avg_vol: int = 150_000,
) -> pd.DataFrame:
    """
    Xác định Top cổ phiếu dẫn sóng (Leaders) mạnh nhất từ các nhóm ngành hàng đầu.
    
    Quy trình:
    1. Lọc và lấy top các ngành mạnh nhất (ưu tiên Leading -> Improving, hoặc sắp xếp theo RS-Ratio & RS-Momentum).
    2. Với mỗi ngành mạnh, lọc các mã đạt thanh khoản trung bình (avg_vol_20 >= min_avg_vol).
    3. Chọn ra Top N cổ phiếu có Mansfield RS cao nhất trong ngành đó.
    4. Gộp toàn bộ danh mục và sắp xếp từ lớn đến bé theo Mansfield RS (Leader toàn diện).
    5. Đầy đủ các trường định lượng: Mã CK, Ngành, Pha RRG Ngành, Giá Hiện Tại, % Biến Động, Khối Lượng,
       Tỷ Lệ Vol (Vol/MA20), Mansfield RS, Tín Hiệu VSA (3P), Close Pos, Vị Thế Đáy (Higher Low).
    """
    sector_summary = calculate_sector_breadth_and_rs(
        data_dir=data_dir,
        benchmark_symbol="VNINDEX",
        as_of_date=as_of_date,
    )
    if sector_summary.empty:
        return pd.DataFrame()

    # Lọc ngành: Ưu tiên các ngành Leading / Improving trước, nếu không đủ lấy thêm theo thứ tự bảng
    strong_sectors_df = sector_summary[
        sector_summary["Pha RRG"].isin(["Dẫn Dắt (Leading)", "Cải Thiện (Improving)"])
    ]
    if len(strong_sectors_df) < top_n_sectors:
        # Bổ sung thêm các ngành xếp đầu danh sách để đảm bảo đủ top_n_sectors
        needed = top_n_sectors - len(strong_sectors_df)
        remaining = sector_summary[~sector_summary["Nhóm Ngành"].isin(strong_sectors_df["Nhóm Ngành"])].head(needed)
        selected_sectors_df = pd.concat([strong_sectors_df, remaining], ignore_index=True)
    else:
        selected_sectors_df = strong_sectors_df.head(top_n_sectors)

    bm_df = load_benchmark_data(data_dir, "VNINDEX")
    cutoff_ts = pd.to_datetime(as_of_date) if as_of_date else None
    if bm_df is not None and cutoff_ts is not None:
        bm_df = bm_df[pd.to_datetime(bm_df["date"]) <= cutoff_ts]

    all_leader_rows = []

    for _, sec_row in selected_sectors_df.iterrows():
        sec_name = sec_row["Nhóm Ngành"]
        rrg_phase = sec_row["Pha RRG"]
        sym_list = SECTOR_MAPPING.get(sec_name, [])

        sector_stocks = []
        for sym in sym_list:
            df = load_stock_data(sym, data_dir, max_bars=120, include_orderflow=False)
            if df is None or df.empty or len(df) < 30:
                continue

            if cutoff_ts is not None:
                df = df[pd.to_datetime(df["date"]) <= cutoff_ts]
                if df.empty or len(df) < 30:
                    continue

            # Kiểm tra thanh khoản trung bình 20 phiên
            vol_ma20 = float(df["volume"].rolling(20, min_periods=10).mean().iloc[-1])
            if vol_ma20 < min_avg_vol:
                continue

            df_rs = calculate_mansfield_rs(df, bm_df, sma_period=50)
            from src.vsa_engine import analyze_vsa
            df_vsa = analyze_vsa(df_rs)

            last_r = df_vsa.iloc[-1]
            prev_r = df_vsa.iloc[-2] if len(df_vsa) > 1 else last_r
            c_now = float(last_r["close"])
            c_prev = float(prev_r["close"])
            chg_pct = ((c_now - c_prev) / max(c_prev, 1e-6)) * 100.0

            # Tín hiệu VSA 3 phiên gần nhất
            recent_3 = df_vsa.tail(3)
            sig_rows = recent_3[recent_3["vsa_signal"] != ""]
            vsa_label = str(sig_rows.iloc[-1]["vsa_signal"]) if not sig_rows.empty else "—"

            # Vị thế đáy: Kiểm tra Đáy 10 phiên gần nhất so với Đáy 10-25 phiên trước (Higher Low)
            lows = df_vsa["low"].values
            low_recent = np.min(lows[-10:]) if len(lows) >= 10 else lows[-1]
            low_prior = np.min(lows[-25:-10]) if len(lows) >= 25 else low_recent
            if low_recent > low_prior * 1.01:
                bottom_status = "Đáy Sau Cao Hơn (Higher Low)"
            elif low_recent >= low_prior * 0.98:
                bottom_status = "Giữ Nền Đáy Bằng (Double Bottom)"
            else:
                bottom_status = "Thủng Đáy Gần (Lower Low)"

            sector_stocks.append({
                "Mã CK": sym,
                "Ngành": sec_name,
                "Pha RRG Ngành": rrg_phase,
                "Giá Hiện Tại": round(c_now, 2),
                "% Biến Động": round(chg_pct, 2),
                "Khối Lượng": int(last_r["volume"]),
                "Tỷ Lệ Vol (Vol/MA20)": round(float(last_r.get("vol_ratio", 1.0)), 2),
                "Mansfield RS": round(float(last_r.get("mansfield_rs", 0.0)), 2),
                "Tín Hiệu VSA (3P)": vsa_label,
                "Close Pos": round(float(last_r.get("close_pos", 0.5)), 2),
                "Vị Thế Đáy (Higher Low)": bottom_status,
            })

        if sector_stocks:
            sec_df_stocks = pd.DataFrame(sector_stocks)
            # Lấy top_n_stocks_per_sector theo Mansfield RS giảm dần
            top_stocks_in_sec = sec_df_stocks.sort_values(by="Mansfield RS", ascending=False).head(top_n_stocks_per_sector)
            all_leader_rows.extend(top_stocks_in_sec.to_dict("records"))

    if not all_leader_rows:
        return pd.DataFrame()

    out_df = pd.DataFrame(all_leader_rows)
    # Sắp xếp toàn bộ từ mạnh nhất đến thấp nhất theo Mansfield RS
    out_df = out_df.sort_values(by="Mansfield RS", ascending=False).reset_index(drop=True)
    return out_df
