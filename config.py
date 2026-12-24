import os
import tempfile
from pathlib import Path

# ==============================================================================
# CẤU HÌNH ĐƯỜNG DẪN DỮ LIỆU FIREANT (HỖ TRỢ LOCAL & STREAMLIT CLOUD)
# ==============================================================================
LOCAL_DATA_DIR = Path(r"D:\Du lieu FireAnt")
IS_LOCAL_DATA = LOCAL_DATA_DIR.exists() and LOCAL_DATA_DIR.is_dir()
CLOUD_EOD_DIR = Path(os.getenv("CLOUD_EOD_DIR", str(Path(tempfile.gettempdir()) / "fireant_eod")))

DATA_DIR = LOCAL_DATA_DIR if IS_LOCAL_DATA else CLOUD_EOD_DIR

# Thư mục EOD mặc định của FireAnt MetaKit / AmiBroker (nếu không dùng CSV/XLSX rời)
AMIBROKER_EOD_DIR = DATA_DIR / "AmiBroker" / "EOD"


def get_gdrive_eod_file_id() -> str:
    """Đọc GDRIVE_EOD_FILE_ID từ biến môi trường hoặc st.secrets (cho Streamlit Cloud)."""
    env_id = os.getenv("GDRIVE_EOD_FILE_ID", "").strip()
    if env_id:
        return env_id
    try:
        import streamlit as st
        if "GDRIVE_EOD_FILE_ID" in st.secrets:
            return str(st.secrets["GDRIVE_EOD_FILE_ID"]).strip()
    except Exception:
        pass
    return ""


GDRIVE_EOD_FILE_ID = get_gdrive_eod_file_id()

# Mã chỉ số tham chiếu mặc định để tính Mansfield Relative Strength (RS)
DEFAULT_BENCHMARK = "VNINDEX"
BENCHMARK_CANDIDATES = ["VNINDEX", "VN-INDEX", "^VNINDEX", "VN30", "HNXINDEX"]

# ==============================================================================
# NGƯỠNG PHÂN TÍCH VSA (VOLUME SPREAD ANALYSIS)
# ==============================================================================
VSA_LOOKBACK = 20        # Chu kỳ trung bình trượt (Rolling Mean) cho Spread & Volume

SPREAD_NARROW = 0.8      # Biên độ giá hẹp (< 0.8 lần trung bình 20 phiên)
SPREAD_WIDE = 1.3        # Biên độ giá rộng (> 1.3 lần trung bình 20 phiên)

VOL_DRYUP = 0.70         # Khối lượng cạn kiệt (<= 0.70 lần trung bình 20 phiên)
VOL_HIGH = 1.5           # Khối lượng cao (> 1.5 lần trung bình 20 phiên)
VOL_ULTRA = 1.8          # Khối lượng đột biến / cực đại (> 1.8 lần trung bình 20 phiên)

CLOSE_HIGH = 0.7         # Đóng cửa ở vùng cao của thanh nến (> 70% biên độ)
CLOSE_SOS = 0.75         # Đóng cửa sát đỉnh cho tín hiệu SOS (> 75% biên độ)
CLOSE_STOPPING = 0.4     # Ngưỡng rút chân tối thiểu cho Stopping Volume (> 40% biên độ)
CLOSE_LOW = 0.35         # Đóng cửa sát đáy (< 35% biên độ)

# ==============================================================================
# NGƯỠNG MẪU HÌNH VCP (VOLATILITY CONTRACTION PATTERN - MARK MINERVINI)
# ==============================================================================
VCP_LOOKBACK = 60                # Số phiên khảo sát cấu trúc co hẹp VCP (60 phiên gần nhất)
VCP_SWING_WINDOW = 3             # Bán kính xác định đỉnh/đáy cục bộ (Swing High / Swing Low)
VCP_VOL_MA_PERIOD = 50           # Chu kỳ trung bình khối lượng kiểm tra cạn cung VCP
VCP_FINAL_VOL_RATIO = 0.6        # Khối lượng nhịp cuối < 0.6 lần trung bình 50 phiên
VCP_MIN_CONTRACTIONS = 2         # Số vòng co hẹp tối thiểu (V1, V2, ... lý tưởng là 2-4 vòng)
VCP_CONTRACTION_TOLERANCE = 0.95 # Yêu cầu Depth sau nhỏ hơn Depth trước (Depth_k+1 < Depth_k * 0.95)

# ==============================================================================
# NGƯỠNG SỨC MẠNH TƯƠNG ĐỐI (MANSFIELD RELATIVE STRENGTH)
# ==============================================================================
RS_SMA_PERIOD = 50       # Chu kỳ SMA của RS theo chuẩn Mansfield (D1: 50 phiên ~ 10 tuần)
RS_SLOPE_LOOKBACK = 5    # Số phiên tính độ dốc (Slope) của đường Mansfield RS

# ==============================================================================
# NGƯỠNG DÒNG TIỀN & ORDERFLOW (CVD - CUMULATIVE VOLUME DELTA)
# ==============================================================================
CVD_DIVERGENCE_WINDOW = 20  # Cửa sổ phát hiện phân kỳ Cung - Cầu (Giá vs CVD)

# ==============================================================================
# BẢNG MÀU GIAO DIỆN & NHÃN VSA (DARK THEME DASHBOARD)
# ==============================================================================
VSA_SIGNAL_CONFIG = {
    "Spring (Rũ bỏ đáy)": {
        "short": "SPRING",
        "color": "#a855f7",       # Tím hoa cà (Rũ bỏ đáy Wyckoff)
        "position": "below",
        "type": "bullish",
        "desc": (
            "SPRING - Wyckoff Spring (Rũ bỏ đáy): Giá nhúng thủng hỗ trợ đáy 10 phiên trước để bẫy phe bán "
            "nhưng rút chân mạnh mẽ đóng cửa trở lại trên đáy cũ (Close Pos >= 50%). "
            "Hành động rũ cung kinh điển của Smart Money trước khi bước vào sóng tăng mới."
        ),
    },
    "Test Spring (Kiểm định)": {
        "short": "TEST-SP",
        "color": "#14b8a6",       # Xanh ngọc
        "position": "below",
        "type": "bullish",
        "desc": (
            "TEST-SP - Test of Spring (Kiểm định sau Spring): Xuất hiện 1-3 phiên sau cây nến Spring, "
            "giá quay lại kiểm tra vùng đáy Spring với biên độ hẹp (Spread <= 0.85x) và thanh khoản cạn kiệt (Vol <= 0.70x MA20). "
            "Xác nhận nguồn cung trôi nổi đã được triệt tiêu hoàn toàn, điểm mở vị thế có tỷ lệ R:R tối ưu."
        ),
    },
    "Buying Climax (Mua cao trào)": {
        "short": "BC",
        "color": "#ea580c",       # Cam đậm
        "position": "above",
        "type": "bearish_warning",
        "desc": (
            "BC - Buying Climax (Mua cao trào): Sau nhịp tăng dốc (>= 12%/5P), khối lượng bùng nổ cực đại (>= 2.2x MA20) "
            "nhưng nến xuất hiện râu trên (>= 25%) hoặc giá đóng cửa tụt khỏi đỉnh (Close Pos <= 80%). "
            "Cho thấy Smart Money đang tận dụng sự hưng phấn của đám đông để phân phối lượng hàng lớn ra thị trường."
        ),
    },
    "LPS (Sau SOS)": {
        "short": "LPS",
        "color": "#AEEA00",       # Xanh nõn chuối sáng (Điểm mua Wyckoff LPS sau SOS)
        "position": "below",
        "type": "bullish",
        "desc": (
            "LPS - Last Point of Support (Điểm tựa cuối sau SOS): Nhịp điều chỉnh rũ bỏ cạn cung "
            "(Vol < 0.78x MA20) sau phiên bùng nổ SOS, giá đóng cửa giữ vững trên thân nến SOS. "
            "Đây là điểm mua an toàn chuẩn Wyckoff trước khi bước vào nhịp đẩy giá (Markup)."
        ),
    },
    "SOS / Breakout": {
        "short": "SOS",
        "color": "#00E676",       # Xanh lục Neon
        "position": "above",
        "type": "bullish",
        "desc": (
            "SOS - Sign of Strength (Dấu hiệu Sức mạnh / Bứt phá): Nến tăng thân rộng (> 1.3x), "
            "đóng cửa sát đỉnh (> 75%), đi kèm khối lượng bùng nổ (> 1.5x MA20) xác nhận dòng tiền lớn nhập cuộc."
        ),
    },
    "Test Cung": {
        "short": "TEST",
        "color": "#29B6F6",       # Xanh dương sáng
        "position": "below",
        "type": "bullish",
        "desc": (
            "TEST - Test for Supply (Kiểm định Cung): Giá nhúng xuống trong phiên để kiểm tra lượng hàng "
            "bán ra nhưng khối lượng cạn kiệt (< 0.75x MA20) và rút chân đóng cửa ở nửa trên."
        ),
    },
    "No Supply": {
        "short": "NS",
        "color": "#00E5FF",       # Cyan sáng
        "position": "below",
        "type": "bullish",
        "desc": (
            "NS - No Supply (Cạn cung): Nến biên độ hẹp (< 0.8x), khối lượng cạn kiệt (< 0.75x MA20) "
            "và thấp hơn phiên trước, cho thấy phe bán đã kiệt sức."
        ),
    },
    "Stopping Volume": {
        "short": "SV",
        "color": "#FFD600",       # Vàng kim
        "position": "below",
        "type": "bullish",
        "desc": (
            "SV - Stopping Volume (Khối lượng Dừng giảm): Nến giảm với khối lượng cực đại (> 1.8x MA20) "
            "nhưng rút chân đóng cửa > 40% biên độ, báo hiệu dòng tiền lớn đang bắt đáy hấp thụ lực bán tháo."
        ),
    },
    "Upthrust / Climax": {
        "short": "UT",
        "color": "#FF1744",       # Đỏ tươi
        "position": "above",
        "type": "bearish",
        "desc": (
            "UT - Upthrust / Buying Climax (Bẫy Tăng Giá / Cao trào Mua): Giá vượt đỉnh ngắn hạn trong phiên "
            "nhưng bị xả ngược mạnh khiến đóng cửa sát đáy (< 35% biên độ) kèm khối lượng lớn (> 1.5x MA20). "
            "Cảnh báo phân phối hoặc rũ bỏ mạnh — hạn chế mua đuổi, cân nhắc chốt lời."
        ),
    },
    "No Demand (Tăng thiếu cầu)": {
        "short": "ND",
        "color": "#f59e0b",       # Vàng cam cảnh báo
        "position": "above",
        "type": "bearish_warning",
        "desc": (
            "ND - No Demand (Tăng thiếu cầu): Nến tăng thân hẹp, Vol cạn kiệt dưới MA20 Vol "
            "và thấp hơn phiên trước, thể hiện Smart Money không mặn mà mua lên, tiềm ẩn bẫy hồi phục kỹ thuật."
        ),
    },
    "EVR - Phân phối ngầm (Dumping)": {
        "short": "EVR-D",
        "color": "#dc2626",       # Đỏ cảnh báo
        "position": "above",
        "type": "bearish_warning",
        "desc": (
            "EVR-D - Effort vs Result (Phân phối ngầm / Cản trên): Khối lượng giao dịch đột biến (>= 1.5x MA20) "
            "nhưng biên độ nến hẹp (<= 0.8x) xuất hiện ở vùng đỉnh 60 phiên hoặc cách xa MA50 (> 15%). "
            "Nỗ lực đẩy giá lớn nhưng bị lực cung xả ngầm chặn mạnh ở trên."
        ),
    },
    "EVR - Hấp thụ cung (Absorption)": {
        "short": "EVR-A",
        "color": "#0284c7",       # Xanh lam
        "position": "below",
        "type": "bullish",
        "desc": (
            "EVR-A - Effort vs Result (Hấp thụ cung / Vượt cản): Khối lượng giao dịch đột biến (>= 1.5x MA20) "
            "với biên độ nến hẹp (<= 0.8x) xuất hiện ở vùng nền tích lũy, gần MA20/MA50 hoặc sau nhịp rũ. "
            "Thể hiện Smart Money đang nỗ lực hấp thụ toàn bộ lượng cung trôi nổi."
        ),
    },
    "ABS-CLUSTER (Hấp thụ nền đa phiên)": {
        "short": "ABS-CLUSTER",
        "color": "#06b6d4",       # Cyan ngọc (Hấp thụ nền đa phiên)
        "position": "below",
        "type": "bullish",
        "desc": (
            "ABS-CLUSTER - Multi-Bar Absorption Cluster (Hấp thụ nền giá đa phiên): "
            "Sau phiên bán tháo mạnh, giá giữ vững vùng đáy hoảng loạn qua 1-4 phiên kèm lũy kế "
            "Cầu Chủ Động (CVD Delta) dương và thanh khoản cạn dần, phản ánh nguồn cung giá thấp đã cạn kiệt."
        ),
    },
    "Absorption / Effort vs Result": {
        "short": "EVR",
        "color": "#FF9100",       # Cam sáng (Tương thích ngược)
        "position": "above",
        "type": "neutral",
        "desc": (
            "EVR - Effort vs Result (Nỗ lực không tương xứng Kết quả): Khối lượng giao dịch "
            "đột biến (> 1.5x MA20) nhưng biên độ giá hẹp (< 0.8x)."
        ),
    },
}

