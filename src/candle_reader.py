from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from src.vsa_engine import detect_multi_bar_absorption_cluster

VN30_SYMBOLS = [
    "ACB", "BCM", "BID", "BVH", "CTG", "FPT", "GAS", "GVR", "HDB", "HPG",
    "MBB", "MSN", "MWG", "PLX", "POW", "SAB", "SHB", "SSB", "SSI", "STB",
    "TCB", "TPB", "VCB", "VHM", "VIB", "VIC", "VJC", "VNM", "VPB", "VRE",
]
_VN30_BREADTH_CACHE: Dict[str, Dict[str, Any]] = {}


def get_market_breadth_stats(
    as_of_date: Optional[str] = None,
    data_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Tính độ rộng rổ VN30 an toàn (số mã tăng, giảm, giảm >= 2%).
    Sử dụng cache theo ngày để không ảnh hưởng hiệu năng khi quét bảng nến.
    """
    cache_key = str(as_of_date or "latest")
    if cache_key in _VN30_BREADTH_CACHE:
        return _VN30_BREADTH_CACHE[cache_key]

    stats: Dict[str, Any] = {
        "total": 0,
        "advancing": 0,
        "declining": 0,
        "unchanged": 0,
        "declining_ge_2pct": 0,
    }
    try:
        from config import DATA_DIR
        from src.data_loader import load_stock_data

        target_dir = data_dir or DATA_DIR
        for sym in VN30_SYMBOLS:
            sdf = load_stock_data(sym, data_dir=target_dir, max_bars=10, include_orderflow=False)
            if sdf is None or len(sdf) < 2:
                continue
            if as_of_date and "date" in sdf.columns:
                d_col = pd.to_datetime(sdf["date"]).dt.strftime("%Y-%m-%d")
                sdf = sdf[d_col <= str(as_of_date)]
                if len(sdf) < 2:
                    continue
            c_now = float(sdf["close"].iloc[-1])
            c_prev = float(sdf["close"].iloc[-2])
            if c_prev <= 0:
                continue
            pct = ((c_now - c_prev) / c_prev) * 100.0
            stats["total"] += 1
            if pct > 0.05:
                stats["advancing"] += 1
            elif pct < -0.05:
                stats["declining"] += 1
                if pct <= -2.0:
                    stats["declining_ge_2pct"] += 1
            else:
                stats["unchanged"] += 1
    except Exception:
        pass

    _VN30_BREADTH_CACHE[cache_key] = stats
    return stats


def _generate_vsa_narrative(
    row: pd.Series,
    prev_row: pd.Series,
    spread_ratio: float,
    vol_ratio: float,
    close_pos: float,
    upper_wick_pct: float,
    lower_wick_pct: float,
    pct_change: float,
    vsa_short_sig: str = "",
    cluster_info: Optional[Dict[str, Any]] = None,
    index_pullback_ctx: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Cây quyết định (Decision Tree) phân cấp ưu tiên nghiêm ngặt từ trên xuống dưới
    để diễn giải chính xác hành vi cung cầu và nỗ lực vs kết quả (Effort vs Result):
    - Ưu tiên 1: Đồng bộ tuyệt đối với Nhãn VSA đã nhận diện (TEST, SOS, NS, UT, LPS, SV, ND, EVR-D, EVR-A)
    - Ưu tiên 2: Nến Bùng nổ Tăng / Đẩy giá mạnh (Strong Bullish Drive)
    - Ưu tiên 3: Áp lực Bán Tháo / Giảm sâu (Strong Bearish Pressure)
    - Ưu tiên 4: Bất thường Nỗ lực vs Kết quả (Effort vs Result - Absorption / Distribution / Churn)
    - Ưu tiên 5: Hành vi Từ chối Giá (Rejection / Wick)
    - Ưu tiên 6: Cạn kiệt Khối lượng (Dry Up - No Demand / Volume Dry-up)
    - Mặc định: Vận động giằng co bình thường quanh vùng tích lũy
    """
    # Chuẩn hóa về thang 0.0 - 1.0 nếu tham số truyền vào là dạng % (0 - 100)
    c_pos = close_pos / 100.0 if close_pos > 1.0 else close_pos
    u_ratio = upper_wick_pct / 100.0 if upper_wick_pct > 1.0 else upper_wick_pct
    l_ratio = lower_wick_pct / 100.0 if lower_wick_pct > 1.0 else lower_wick_pct

    vsa_tag = str(vsa_short_sig or "").strip().upper()

    # -------------------------------------------------------------------------
    # ƯU TIÊN 1: ĐỒNG BỘ TUYỆT ĐỐI VỚI NHÃN VSA ĐÃ NHẬN DIỆN
    # -------------------------------------------------------------------------
    if vsa_tag == "TEST":
        return (
            f"🧪 **Kiểm định Cung thành công (Test for Supply):** Giá nhúng xuống kiểm tra trong phiên rồi "
            f"rút chân đóng cửa sát đỉnh ({c_pos * 100:.0f}%) với thanh khoản cạn kiệt ({vol_ratio:.2f}x MA20). "
            f"Nguồn cung bán tháo đã cạn lịm, chuẩn bị sẵn sàng cho nhịp đẩy giá."
        )
    elif vsa_tag == "SOS":
        return (
            f"🚀 **Bùng nổ Xác nhận Sức mạnh (SOS / Breakout):** Khối lượng bùng nổ ({vol_ratio:.2f}x MA20) "
            f"đẩy giá tăng mạnh {pct_change:+.2f}%, đóng cửa quyết đoán sát đỉnh ({c_pos * 100:.0f}%). "
            f"Phe Mua hấp thụ sạch lực cung và kiểm soát hoàn toàn phiên giao dịch."
        )
    elif vsa_tag == "NS":
        return (
            f"💧 **Cạn cung tích cực (No Supply):** Nến điều chỉnh với biên độ nén hẹp ({spread_ratio:.2f}x) "
            f"và thanh khoản sụt giảm sâu dưới MA20 ({vol_ratio:.2f}x). Lực bán giá thấp đã cạn kiệt."
        )
    elif vsa_tag == "UT":
        return (
            f"🚨 **Bẫy Tăng Giá Thất Bại (Upthrust / Climax):** Nỗ lực vượt đỉnh bất thành, vấp phải lượng cung lớn "
            f"xả dội ngược khiến giá đóng cửa sát đáy ({c_pos * 100:.0f}%) kèm khối lượng lớn ({vol_ratio:.2f}x). "
            f"Cảnh báo rủi ro tạo đỉnh ngắn hạn."
        )
    elif vsa_tag == "LPS":
        return (
            f"🟢 **Điểm Tựa An Toàn (LPS Sau SOS):** Nhịp rũ bỏ kiểm định thành công trên thân nến SOS, "
            f"thanh khoản cạn kiệt dốc xuống ({vol_ratio:.2f}x MA20), bảo toàn cấu trúc tăng giá vững chắc."
        )
    elif vsa_tag == "SV":
        return (
            f"🟡 **Dừng Giảm Khối Lượng Lớn (Stopping Volume):** Khối lượng hấp thụ cực đại ({vol_ratio:.2f}x MA20) "
            f"chặn đứng đà rơi tự do, dòng tiền tổ chức nhập cuộc gom hàng."
        )
    elif vsa_tag == "ND":
        return (
            f"🟠 **Tăng thiếu cầu (No Demand):** Giá hồi nhẹ nhưng thanh khoản cạn kiệt ({vol_ratio:.2f}x MA20). "
            f"Dòng tiền lớn không tham gia mua đẩy, cẩn trọng nhịp hồi phục kỹ thuật."
        )
    elif vsa_tag in ("EVR-D", "EVR"):
        if c_pos <= 0.40 or u_ratio >= 0.45:
            return (
                f"⚠️ **Bất thường Nỗ lực vs Kết quả (Phân phối ngầm):** Nỗ lực đẩy khối lượng rất cao ({vol_ratio:.2f}x) "
                f"nhưng giá bị chặn dội ngược đóng cửa ở nửa dưới ({c_pos * 100:.0f}%). Cảnh báo lực bán chốt lời của Smart Money."
            )
    elif vsa_tag == "EVR-A":
        return (
            f"🔵 **Nỗ lực Hấp Thụ Cung (Absorption):** Khối lượng giao dịch rất lớn ({vol_ratio:.2f}x) nhưng giá chưa thể bứt xa "
            f"do gặp lực bán cản trên; tuy nhiên phe mua vẫn bền bỉ hấp thụ toàn bộ lượng hàng đối ứng."
        )
    elif vsa_tag in ("ABS-EXP", "EXP"):
        return (
            f"🔥 **Bùng nổ kéo trần / Đẩy giá quyết đoán (Absorption Expansion):** "
            f"Phe Mua hoàn toàn áp đảo quét sạch lượng bán ra, đẩy giá đóng cửa kịch trần "
            f"đi kèm thanh khoản bùng nổ ({vol_ratio:.2f}x MA20). Dòng tiền lớn xác nhận nhập cuộc "
            f"hấp thụ toàn bộ nguồn cung cản trở."
        )
    elif vsa_tag == "TEST-PULLBACK":
        idx_ctx = index_pullback_ctx or {}
        piv_low = float(idx_ctx.get("pivot_low", 0.0) or 0.0)
        b_stats = idx_ctx.get("breadth", {})
        dec_cnt = int(b_stats.get("declining", 0) or 0)
        dec_2pct = int(b_stats.get("declining_ge_2pct", 0) or 0)
        adv_cnt = int(b_stats.get("advancing", 0) or 0)
        tot_cnt = int(b_stats.get("total", 0) or 0)
        breadth_note = (
            f"Thống kê rổ VN30 ({tot_cnt} mã): **{adv_cnt} mã tăng**, **{dec_cnt} mã giảm** "
            f"(trong đó **{dec_2pct} mã giảm >= 2%**)"
            if tot_cnt > 0
            else "Độ rộng rổ VN30 phân hóa nhẹ, chưa có áp lực bán tháo diện rộng"
        )
        return (
            f"🧪 **Lùi kiểm tra cung chỉ số (TEST-PULLBACK):** Chỉ số lùi nhẹ ({pct_change:+.2f}%) "
            f"quanh/dưới mốc Pivot đáy gần nhất ({piv_low:,.2f}), nhưng thanh khoản suy giảm so với phiên trước "
            f"và thấp hơn MA20 ({vol_ratio:.2f}x MA20) cho thấy áp lực bán không dâng cao. "
            f"{breadth_note}, **chưa xác nhận bẫy gãy nền**."
        )
    elif vsa_tag == "ABS-CLUSTER" or (cluster_info and cluster_info.get("is_abs_cluster", False)):
        c_info = cluster_info or {}
        panic_date = c_info.get("panic_date", "gần đây") or "gần đây"
        post_cnt = int(c_info.get("post_panic_bars_count", 1) or 1)
        cum_cvd = float(c_info.get("cum_cvd_delta", 0.0) or 0.0)
        return (
            f"🧲 **Hấp thụ nền giá đa phiên (Multi-Bar Absorption):** Sau phiên bán tháo (ngày {panic_date}), "
            f"thị trường đã duy trì giữ vững vùng đáy hỗ trợ qua {post_cnt} phiên. "
            f"Lực cầu chủ động tích lũy (CVD Delta) ghi nhận sự hấp thụ trở lại ({cum_cvd:,.0f} CP). "
            f"Phiên hôm nay tăng mạnh nhưng thanh khoản thấp ({vol_ratio:.2f}x MA20) phản ánh nguồn cung giá thấp "
            f"tạm thời cạn kiệt, cần thêm 1 phiên SOS bùng nổ thanh khoản vượt cản để xác nhận hoàn tất vùng đáy."
        )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 2: BÙNG NỔ KÉO TRẦN / ĐẨY GIÁ QUYẾT ĐOÁN (ABSORPTION EXPANSION)
    # -------------------------------------------------------------------------
    if pct_change >= 5.0 and c_pos >= 0.85 and vol_ratio >= 1.2:
        return (
            f"🔥 **Bùng nổ kéo trần / Đẩy giá quyết đoán (Absorption Expansion):** "
            f"Phe Mua hoàn toàn áp đảo quét sạch lượng bán ra, đẩy giá đóng cửa kịch trần "
            f"đi kèm thanh khoản bùng nổ ({vol_ratio:.2f}x MA20). Dòng tiền lớn xác nhận nhập cuộc "
            f"hấp thụ toàn bộ nguồn cung cản trở."
        )
    if pct_change >= 5.0 and c_pos >= 0.85:
        return (
            f"🔥 **Tăng kịch trần / Tiết cung dư mua (Locked Ceiling Drive):** "
            f"Cổ phiếu tăng mạnh {pct_change:+.2f}% và đóng cửa kịch trần ({c_pos * 100:.0f}%), "
            f"phe Bán gần như tiết cung không nhả hàng khiến thanh khoản ở mức {vol_ratio:.2f}x MA20."
        )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 3: BẮT NẾN BÙNG NỔ TĂNG / ĐẨY GIÁ MẠNH (DÙ CHƯA GÁN NHÃN SOS)
    # -------------------------------------------------------------------------
    if pct_change >= 2.0 and vol_ratio >= 1.5 and c_pos >= 0.70:
        return (
            f"🔥 **Dòng tiền lớn gia tăng đột biến (Strong Bullish Drive):** Khối lượng nổ lớn ({vol_ratio:.2f}x MA20) "
            f"đi kèm nỗ lực đẩy giá tăng {pct_change:+.2f}%, đóng cửa sát đỉnh phiên ({c_pos * 100:.0f}%). "
            f"Lực cầu chủ động hoàn toàn áp đảo phe bán."
        )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 4: BẮT NẾN ÁP LỰC BÁN THÁO / GIẢM SÂU
    # -------------------------------------------------------------------------
    if pct_change <= -1.5 and c_pos <= 0.35 and spread_ratio >= 1.2:
        return (
            f"🔻 **Phe Bán áp đảo toàn diện (Strong Bearish Pressure):** Biên độ giảm mở rộng ({spread_ratio:.2f}x) "
            f"ép giá đóng cửa sát đáy nến ({c_pos * 100:.0f}%), áp lực cung thoát hàng chủ động chiếm ưu thế."
        )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 4: BẤT THƯỜNG NỖ LỰC VS KẾT QUẢ & NẾN KHỐI LƯỢNG LỚN (VOL >= 1.5x)
    # -------------------------------------------------------------------------
    if vol_ratio >= 1.5:
        if spread_ratio <= 1.2:
            if c_pos >= 0.60:
                return (
                    f"🔵 **Nỗ lực Hấp Thụ Cung (Absorption):** Khối lượng giao dịch rất lớn ({vol_ratio:.2f}x) nhưng giá chưa thể bứt xa "
                    f"do gặp lực bán cản trên; tuy nhiên phe mua vẫn bền bỉ hấp thụ toàn bộ lượng hàng đối ứng."
                )
            elif c_pos <= 0.40 or u_ratio >= 0.45:
                return (
                    f"⚠️ **Bất thường Nỗ lực vs Kết quả (Phân phối ngầm):** Nỗ lực đẩy khối lượng rất cao ({vol_ratio:.2f}x) "
                    f"nhưng giá bị chặn dội ngược đóng cửa ở nửa dưới ({c_pos * 100:.0f}%). Cảnh báo lực bán chốt lời của Smart Money."
                )
            else:
                return (
                    f"⚡ **Tranh chấp dữ dội (High Volume Churn):** Khối lượng khớp lệnh cực lớn ({vol_ratio:.2f}x) nhưng giá kẹt lại "
                    f"ở vùng giữa thân nến ({c_pos * 100:.0f}%). Hai phe Mua và Bán đang so kè quyết liệt tại vùng cản/hỗ trợ."
                )
        else:
            # Biên độ mở rộng (spread_ratio > 1.2) kèm khối lượng lớn (vol_ratio >= 1.5x)
            if pct_change > 0:
                if c_pos >= 0.50:
                    return (
                        f"🔥 **Dòng tiền lớn gia tăng mạnh (High Volume Expansion):** Khối lượng bùng nổ ({vol_ratio:.2f}x MA20) "
                        f"mở rộng biên độ ({spread_ratio:.2f}x), phe Mua chủ động đẩy giá tăng {pct_change:+.2f}%. "
                        f"Dù gặp áp lực cung cản trên (đóng cửa {c_pos * 100:.0f}%), dòng tiền lớn vẫn giữ vững quyền kiểm soát."
                    )
                else:
                    return (
                        f"⚠️ **Áp lực Cung dội ngược (High Volume Rejection):** Nỗ lực đẩy khối lượng lớn ({vol_ratio:.2f}x MA20) "
                        f"và biên độ rộng ({spread_ratio:.2f}x) nhưng giá bị xả ép đóng cửa nửa dưới ({c_pos * 100:.0f}%). "
                        f"Cảnh báo áp lực chốt lời của Smart Money."
                    )
            else:
                return (
                    f"🔻 **Áp lực Bán khối lượng lớn (High Volume Supply):** Khối lượng đột biến ({vol_ratio:.2f}x MA20) "
                    f"đi kèm biên độ giảm mở rộng ({spread_ratio:.2f}x) ép giá giảm {pct_change:+.2f}%, phe Bán hoàn toàn chiếm ưu thế."
                )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 5: HÀNH VI TỪ CHỐI GIÁ (REJECTION / WICK)
    # -------------------------------------------------------------------------
    if u_ratio >= 0.45 and c_pos <= 0.45:
        return (
            f"⚡ **Áp lực Cung chặn trên (Upper Wick Rejection):** Nỗ lực kéo giá trong phiên bị lực bán dội ngược, "
            f"để lại râu nến trên dài ({u_ratio * 100:.1f}%), phe Bán tạm thời chiếm ưu thế."
        )

    if l_ratio >= 0.40 and c_pos >= 0.55:
        return (
            f"🧲 **Lực Cầu rút chân nâng đỡ (Support Absorption):** Giá nhúng sâu kiểm định hỗ trợ nhưng lực mua chủ động "
            f"lập tức nhập cuộc kéo nến đóng cửa nửa trên ({c_pos * 100:.0f}%), râu dưới dài ({l_ratio * 100:.1f}%)."
        )

    # -------------------------------------------------------------------------
    # ƯU TIÊN 6: CẠN KIỆT KHỐI LƯỢNG (DRY UP)
    # -------------------------------------------------------------------------
    if vol_ratio <= 0.75 and spread_ratio <= 0.85:
        if pct_change >= 0:
            return (
                f"🟠 **Tăng thiếu cầu (No Demand):** Giá hồi nhẹ nhưng thanh khoản cạn kiệt ({vol_ratio:.2f}x MA20). "
                f"Dòng tiền lớn không tham gia mua đẩy, cẩn trọng nhịp hồi phục kỹ thuật."
            )
        else:
            return (
                f"💧 **Áp lực Bán cạn kiệt (Volume Dry-up):** Nhịp điều chỉnh biên độ hẹp kèm khối lượng tụt giảm mạnh "
                f"({vol_ratio:.2f}x MA20). Phe bán không còn mặn mà hạ giá."
            )

    # -------------------------------------------------------------------------
    # ƯU TIÊN CUỐI TRƯỚC KHI RƠI VÀO MẶC ĐỊNH: BÙNG NỔ KÉO TRẦN / ĐẨY GIÁ MẠNH
    # -------------------------------------------------------------------------
    if pct_change >= 5.0 and c_pos >= 0.85 and vol_ratio >= 1.2:
        return (
            f"🔥 **Bùng nổ kéo trần / Đẩy giá quyết đoán (Absorption Expansion):** "
            f"Phe Mua hoàn toàn áp đảo quét sạch lượng bán ra, đẩy giá đóng cửa kịch trần "
            f"đi kèm thanh khoản bùng nổ ({vol_ratio:.2f}x MA20). Dòng tiền lớn xác nhận nhập cuộc "
            f"hấp thụ toàn bộ nguồn cung cản trở."
        )

    # -------------------------------------------------------------------------
    # MẶC ĐỊNH (ƯU TIÊN CUỐI CÙNG)
    # -------------------------------------------------------------------------
    return (
        f"⚖️ **Vận động giằng co bình thường:** Nến biến động tự nhiên với biên độ ({spread_ratio:.2f}x MA20) "
        f"và khối lượng ({vol_ratio:.2f}x MA20) ở mức trung bình, cung cầu cân bằng quanh vùng tích lũy."
    )


def analyze_single_candle(
    df: pd.DataFrame,
    target_idx: int = -1,
    symbol: str = "",
    breadth_stats: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Bóc tách và giải mã chuyên sâu hành động giá (Price Action) và khối lượng (Volume)
    của một cây nến cụ thể theo chuẩn VSA Tom Williams / Richard Wyckoff:
    1. Các thành phần hình học cây nến: Open, High, Low, Close, Thân nến, Râu trên, Râu dưới.
    2. Vị trí đóng cửa (Close Position) = (Close - Low) / (High - Low) từ 0% đến 100%.
    3. Biên độ giá dao động (Spread = High - Low) so với MA20 Spread:
       - Rộng đột biến (> 1.3x)
       - Bình thường (0.8x - 1.3x)
       - Nén siêu hẹp (< 0.8x)
    4. Khối lượng giao dịch (Volume) so với MA20 Vol:
       - Cực đại (> 1.8x)
       - Bùng nổ / Cao (> 1.4x)
       - Bình thường (0.75x - 1.4x)
       - Cạn kiệt (< 0.75x)
    5. Diễn giải hành vi cung cầu của Smart Money (VSA Action Narrative) kết hợp
       chính xác tương quan giữa Spread và Volume (Effort vs Result).
    """
    if df is None or df.empty:
        return {}

    n_bars = len(df)
    if target_idx < 0:
        actual_idx = n_bars + target_idx
    else:
        actual_idx = target_idx

    if actual_idx < 0 or actual_idx >= n_bars:
        actual_idx = n_bars - 1

    row = df.iloc[actual_idx]
    prev_row = df.iloc[actual_idx - 1] if actual_idx > 0 else row

    o = float(row["open"])
    h = float(row["high"])
    l = float(row["low"])
    c = float(row["close"])
    v = float(row["volume"])
    c_prev = float(prev_row["close"])
    v_prev = float(prev_row["volume"]) if actual_idx > 0 else v
    pct_change = ((c - c_prev) / max(c_prev, 1e-4)) * 100.0

    raw_spread = float(h - l)
    # Nếu trần/sàn cứng (High == Low == Close) nhưng giá biến động mạnh so với phiên trước:
    if raw_spread == 0 and abs(pct_change) >= 1.5:
        spread = max(abs(c - c_prev), 1e-4)
        body = spread
        body_pct = 100.0
        close_pos = 1.0 if pct_change > 0 else 0.0
        upper_wick = 0.0
        lower_wick = 0.0
        if pct_change > 0:
            candle_type = "Nến Tăng (Bullish)"
            candle_color = "#10B981"
        else:
            candle_type = "Nến Giảm (Bearish)"
            candle_color = "#EF4444"
    else:
        spread = max(raw_spread, 1e-4)
        body = abs(c - o)
        body_pct = (body / spread) * 100.0

        # Tính râu trên và râu dưới
        if c >= o:
            upper_wick = max(0.0, h - c)
            lower_wick = max(0.0, o - l)
            candle_type = "Nến Tăng (Bullish)"
            candle_color = "#10B981"
        else:
            upper_wick = max(0.0, h - o)
            lower_wick = max(0.0, c - l)
            candle_type = "Nến Giảm (Bearish)"
            candle_color = "#EF4444"

        # Vị trí đóng cửa Close Position (0.0 -> 1.0)
        close_pos = max(0.0, min(1.0, (c - l) / spread))

    upper_wick_pct = (upper_wick / spread) * 100.0
    lower_wick_pct = (lower_wick / spread) * 100.0
    close_pos_pct = close_pos * 100.0

    # Phân loại vùng đóng cửa
    if close_pos >= 0.70:
        close_zone = "Đóng sát đỉnh (Upper 30%)"
        close_zone_color = "#10B981"
    elif close_pos <= 0.30:
        close_zone = "Đóng sát đáy (Lower 30%)"
        close_zone_color = "#EF4444"
    else:
        close_zone = "Đóng ở giữa thân (Mid Range)"
        close_zone_color = "#F59E0B"

    # Tính toán Spread so với MA20 Spread
    spread_series = (df["high"] - df["low"]).abs()
    ma20_spread = float(spread_series.iloc[: actual_idx + 1].tail(20).mean())
    spread_ratio = spread / max(ma20_spread, 1e-4)

    if spread_ratio >= 1.3:
        spread_type = "Rộng đột biến (Wide Spread)"
        spread_color = "#00E5FF"
    elif spread_ratio <= 0.8:
        spread_type = "Nén siêu hẹp (Narrow Spread)"
        spread_color = "#A855F7"
    else:
        spread_type = "Biên độ bình thường (Average)"
        spread_color = "#94A3B8"

    # Tính toán Volume so với MA20 Volume
    vol_series = df["volume"]
    ma20_vol = float(vol_series.iloc[: actual_idx + 1].tail(20).mean())
    vol_ratio = v / max(ma20_vol, 1e-4)
    vol_change_pct = ((v - v_prev) / max(v_prev, 1e-4)) * 100.0

    if vol_ratio >= 1.8:
        vol_type = "Khối lượng Cực đại (Ultra High Vol)"
        vol_color = "#EF4444" if c < o else "#10B981"
    elif vol_ratio >= 1.4:
        vol_type = "Khối lượng Bùng nổ (High Vol)"
        vol_color = "#00E5FF"
    elif vol_ratio <= 0.75:
        vol_type = "Khối lượng Cạn kiệt (Low/Dry-up Vol)"
        vol_color = "#38BDF8"
    else:
        vol_type = "Khối lượng Bình thường (Average Vol)"
        vol_color = "#94A3B8"

    # Tín hiệu VSA sẵn có trong dataframe nếu đã qua analyze_vsa
    vsa_signal = str(row.get("vsa_signal", ""))
    vsa_short = str(row.get("vsa_short", ""))
    vsa_desc = str(row.get("vsa_desc", ""))

    # Intraday Guard: nếu vol_ratio < 0.25 cho nhãn cần xác nhận cạn cung
    if vol_ratio < 0.25 and vsa_short in ("LPS", "NS", "TEST") and "[Chờ chốt phiên]" not in vsa_signal:
        vsa_signal = f"{vsa_signal} [Chờ chốt phiên]" if vsa_signal else f"{vsa_short} [Chờ chốt phiên]"

    pct_change = ((c - c_prev) / max(c_prev, 1e-4)) * 100.0

    # Gán nhãn VSA bổ trợ nếu nến tăng kịch trần biên độ rộng
    c_pos_val = close_pos / 100.0 if close_pos > 1.0 else close_pos
    if pct_change >= 5.0 and c_pos_val >= 0.85 and vol_ratio >= 1.2:
        if not vsa_short or vsa_short in ("", "—"):
            vsa_short = "ABS-EXP"
            vsa_signal = "Bùng nổ kéo giá (Absorption Expansion)"
            vsa_desc = "Phe Mua hoàn toàn áp đảo quét sạch cung, đẩy giá kịch trần kèm thanh khoản bùng nổ"

    # Kiểm tra Cụm Hấp Thụ Nền Giá Đa Phiên (Multi-Bar Absorption Cluster) sau Bán Tháo
    cluster_info = detect_multi_bar_absorption_cluster(df, target_idx=actual_idx)
    if cluster_info.get("is_abs_cluster", False):
        if not vsa_short or vsa_short in ("", "—", "ND"):
            vsa_short = "ABS-CLUSTER"
            vsa_signal = "ABS-CLUSTER (Hấp thụ nền đa phiên)"
            vsa_desc = "Cụm hấp thụ nền giá đa phiên sau bán tháo: giữ vững đáy, CVD Delta tích lũy dương và cung giá thấp cạn kiệt"

    # Kiểm tra chẩn đoán Chỉ số Thị trường (VNINDEX / VN30) lùi kiểm tra cung (TEST-PULLBACK)
    eff_sym = str(symbol or row.get("symbol", "") or df.attrs.get("symbol", "")).strip().upper()
    index_pullback_ctx: Optional[Dict[str, Any]] = None
    if eff_sym in ("VNINDEX", "VN-INDEX", "VN30", "^VNINDEX"):
        if -2.0 < pct_change < 0.0 and v < v_prev and vol_ratio < 0.85:
            date_str_cur = pd.to_datetime(row["date"]).strftime("%Y-%m-%d") if "date" in row else ""
            b_stats = breadth_stats if breadth_stats is not None else get_market_breadth_stats(as_of_date=date_str_cur or None)
            piv_low = (
                float(df["low"].iloc[max(0, actual_idx - 10):actual_idx].min())
                if actual_idx > 0
                else l
            )
            vsa_short = "TEST-PULLBACK"
            vsa_signal = "TEST-PULLBACK (Lùi kiểm tra cung)"
            vsa_desc = "Chỉ số lùi nhẹ với thanh khoản suy giảm, chưa xác nhận bẫy gãy nền"
            index_pullback_ctx = {"pivot_low": piv_low, "breadth": b_stats}

    # =========================================================================
    # SINH ĐOẠN VĂN BẢN DIỄN GIẢI HÀNH VI CUNG CẦU (VSA ACTION NARRATIVE)
    # =========================================================================
    action_narrative = _generate_vsa_narrative(
        row=row,
        prev_row=prev_row,
        spread_ratio=spread_ratio,
        vol_ratio=vol_ratio,
        close_pos=close_pos,
        upper_wick_pct=upper_wick_pct,
        lower_wick_pct=lower_wick_pct,
        pct_change=pct_change,
        vsa_short_sig=vsa_short,
        cluster_info=cluster_info,
        index_pullback_ctx=index_pullback_ctx,
    )

    return {
        "date": pd.to_datetime(row["date"]).strftime("%Y-%m-%d"),
        "index": actual_idx,
        "open": round(o, 2),
        "high": round(h, 2),
        "low": round(l, 2),
        "close": round(c, 2),
        "pct_change": round(pct_change, 2),
        "volume": int(v),
        "vol_prev": int(v_prev),
        "vol_change_pct": round(vol_change_pct, 2),
        "spread": round(spread, 2),
        "body": round(body, 2),
        "body_pct": round(body_pct, 1),
        "upper_wick": round(upper_wick, 2),
        "upper_wick_pct": round(upper_wick_pct, 1),
        "lower_wick": round(lower_wick, 2),
        "lower_wick_pct": round(lower_wick_pct, 1),
        "close_pos": round(close_pos, 2),
        "close_pos_pct": round(close_pos_pct, 1),
        "close_zone": close_zone,
        "close_zone_color": close_zone_color,
        "candle_type": candle_type,
        "candle_color": candle_color,
        "ma20_spread": round(ma20_spread, 2),
        "spread_ratio": round(spread_ratio, 2),
        "spread_type": spread_type,
        "spread_color": spread_color,
        "ma20_vol": int(ma20_vol),
        "vol_ratio": round(vol_ratio, 2),
        "vol_type": vol_type,
        "vol_color": vol_color,
        "vsa_signal": vsa_signal,
        "vsa_short": vsa_short,
        "vsa_desc": vsa_desc,
        "action_narrative": action_narrative,
        "absorption_cluster": cluster_info,
    }


def get_recent_candles_table(df: pd.DataFrame, num_bars: int = 25) -> pd.DataFrame:
    """
    Trích xuất bảng dữ liệu chi tiết cho num_bars phiên giao dịch gần nhất,
    sắp xếp từ ngày mới nhất lên đầu bảng để tiện tra cứu nhật ký nến.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    n = len(df)
    take_bars = min(n, num_bars)
    start_i = n - take_bars

    rows = []
    for idx in range(start_i, n):
        c_info = analyze_single_candle(df, target_idx=idx)
        if not c_info:
            continue

        row = df.iloc[idx]

        # 1. Khối ngoại mua/bán ròng (Tỷ VNĐ)
        if "foreign_net_val" in row and pd.notna(row["foreign_net_val"]):
            foreign_val = float(row["foreign_net_val"])
        elif "foreign_buy_val" in row and "foreign_sell_val" in row:
            foreign_val = float(row.get("foreign_buy_val", 0) or 0) - float(row.get("foreign_sell_val", 0) or 0)
        else:
            foreign_val = 0.0
        foreign_ty = round(foreign_val / 1e9, 2)

        # 2. Cầu chủ động ròng (CVD Volume Delta)
        vol_delta = int(round(float(row.get("volume_delta", 0.0) or 0.0), 0))

        # 3. Mansfield RS
        mansfield_rs = round(float(row.get("mansfield_rs", 0.0) or 0.0), 2)

        # 4. Cảnh báo phân kỳ CVD
        cvd_div = str(row.get("cvd_divergence", "") or "").strip()
        if not cvd_div or cvd_div.lower() in ("nan", "none", "không có", ""):
            cvd_warn = "Bình thường"
        else:
            cvd_warn = cvd_div

        # 5. Vị thế các đường MA
        c_price = float(c_info["close"])
        ma20_val = float(row.get("ma20", 0.0) or 0.0)
        ma50_val = float(row.get("ma50", 0.0) or 0.0)
        ma200_val = float(row.get("ma200", 0.0) or 0.0)

        above_list = []
        if ma20_val > 0 and c_price >= ma20_val:
            above_list.append("MA20")
        if ma50_val > 0 and c_price >= ma50_val:
            above_list.append("MA50")
        if ma200_val > 0 and c_price >= ma200_val:
            above_list.append("MA200")

        if ma20_val > 0:
            dist_ma20 = ((c_price - ma20_val) / ma20_val) * 100.0
            if above_list:
                ma_status = f"Trên {', '.join(above_list)} ({dist_ma20:+.1f}%)"
            else:
                ma_status = f"Dưới MA20 ({dist_ma20:+.1f}%)"
        else:
            ma_status = "—"

        rows.append({
            "Ngày": c_info["date"],
            "Đóng Cửa": c_info["close"],
            "% Thay Đổi": c_info["pct_change"],
            "Open": c_info["open"],
            "High": c_info["high"],
            "Low": c_info["low"],
            "Biên Độ (Spread)": c_info["spread"],
            "Tỷ Lệ Spread": f"{c_info['spread_ratio']:.2f}x",
            "Khối Lượng (CP)": c_info["volume"],
            "Tỷ Lệ Vol": f"{c_info['vol_ratio']:.2f}x",
            "Vị Trí Đóng": f"{c_info['close_pos_pct']:.0f}%",
            "Râu Trên": f"{c_info['upper_wick_pct']:.0f}%",
            "Râu Dưới": f"{c_info['lower_wick_pct']:.0f}%",
            "Ký Hiệu VSA": c_info["vsa_short"] if c_info["vsa_short"] else "—",
            "Tín Hiệu VSA": c_info["vsa_signal"] if c_info["vsa_signal"] else "—",
            "NN Mua Ròng (Tỷ)": foreign_ty,
            "Cầu Chủ Động (CVD Delta)": vol_delta,
            "Mansfield RS": mansfield_rs,
            "Cảnh Báo CVD": cvd_warn,
            "Vị Thế MA": ma_status,
            "Diễn Giải Hành Vi": c_info["action_narrative"],
            "_idx": idx,
        })

    if not rows:
        return pd.DataFrame()

    out_df = pd.DataFrame(rows)
    # Sắp xếp ngày mới nhất lên đầu bảng
    out_df = out_df.sort_values(by="_idx", ascending=False).reset_index(drop=True)
    return out_df


def detect_failed_push_alert(
    symbol: str,
    current_price: float,
    pct_change: float,
    current_vol: float,
    vol_ma20: float,
    is_morning_session: bool = True,
) -> Optional[str]:
    """
    Phát hiện Bẫy Kéo Giá / Râu Trên Trong Phiên (Failed Intraday Push Alert):
    Khi giá kéo xanh (>= +0.8%) trong phiên sáng nhưng thanh khoản tụt áp dưới định mức
    (< 50% MA20 Vol), cảnh báo rủi ro bị bán dội râu nến về cuối phiên.
    """
    if is_morning_session and pct_change >= 0.8:
        morning_vol_target = max(float(vol_ma20) * 0.50, 1.0)
        if float(current_vol) < morning_vol_target:
            vol_pct = (float(current_vol) / morning_vol_target) * 100.0
            return (
                f"⚠️ **[CẢNH BÁO BẪY KÉO GIÁ / RÂU TRÊN - {symbol}]**\n"
                f"Giá đang kéo xanh **{current_price:,.2f} ({pct_change:+.2f}%)** nhưng thanh khoản sáng "
                f"rất yếu, chỉ đạt **{current_vol:,.0f} CP** ({vol_pct:.1f}% định mức tối thiểu).\n"
                f"👉 **Hành động:** Tuyệt đối KHÔNG mua đuổi. Áp lực cung chặn trên rất dễ ép tạo râu nến "
                f"dội ngược về cuối phiên. Canh vùng giá xanh để cơ cấu hạ tỷ trọng nếu đang kẹp hàng."
            )
    return None


def check_intraday_push_risk(
    df: pd.DataFrame,
    symbol: str,
    current_price: Optional[float] = None,
    pct_change: Optional[float] = None,
    current_vol: Optional[float] = None,
    is_morning_session: bool = True,
) -> Optional[str]:
    """
    Kiểm tra rủi ro Bẫy Kéo Râu Trên Trong Phiên (Bull Trap Risk) dựa trên bối cảnh D1:
    1. Giá kéo xanh (pct_change >= +1.0% hoặc >= +0.8%).
    2. Thanh khoản phiên sáng tụt áp: current_vol < vol_ma20 * 0.45 (hoặc < 0.50).
    3. Cổ phiếu nằm dưới MA20 (close < ma20) HOẶC có râu trên dài >= 50% trong 3 phiên gần nhất.
    """
    if df is None or df.empty:
        return None

    last = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else last
    c_now = float(current_price if current_price is not None else last["close"])
    c_prev = float(prev["close"])
    pct = float(pct_change if pct_change is not None else ((c_now - c_prev) / max(c_prev, 1e-4)) * 100.0)
    vol_now = float(current_vol if current_vol is not None else last.get("volume", 0.0) or 0.0)

    if "vol_ma20" in df.columns and pd.notna(last.get("vol_ma20")) and float(last.get("vol_ma20", 0.0)) > 0:
        vol_ma20 = float(last["vol_ma20"])
    else:
        vol_ma20 = float(df["volume"].tail(20).mean())

    if "ma20" in df.columns and pd.notna(last.get("ma20")) and float(last.get("ma20", 0.0)) > 0:
        ma20 = float(last["ma20"])
    else:
        ma20 = float(df["close"].tail(20).mean())

    below_ma20 = c_now < ma20

    # Kiểm tra lịch sử râu trên dài >= 50% trong 3 phiên gần nhất
    has_long_upper_wick = False
    for _, r in df.tail(3).iterrows():
        h_r = float(r["high"])
        l_r = float(r["low"])
        o_r = float(r["open"])
        c_r = float(r["close"])
        sp = max(h_r - l_r, 1e-4)
        u_wick = max(0.0, h_r - max(o_r, c_r))
        if (u_wick / sp) >= 0.50:
            has_long_upper_wick = True
            break

    if pct >= 1.0 and vol_now < (vol_ma20 * 0.45) and (below_ma20 or has_long_upper_wick):
        return detect_failed_push_alert(
            symbol=symbol,
            current_price=c_now,
            pct_change=pct,
            current_vol=vol_now,
            vol_ma20=vol_ma20,
            is_morning_session=is_morning_session,
        )
    return None


