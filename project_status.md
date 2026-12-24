# 📊 BÁO CÁO HIỆN TRẠNG DỰ ÁN (PROJECT STATUS)
**Tên hệ thống:** Hệ Thống Phân Tích Định Lượng & Tầm Soát Cổ Phiếu Đa Tầng (VSA – VCP – Mansfield RS – Orderflow – Early Reversal)  
**Thư mục gốc dự án:** `d:\Antigravyti\Kiemcom_chungkhoan`  
**Nguồn dữ liệu kết nối thực tế:** `D:\Du lieu FireAnt` (Hỗ trợ đồng thời kho dữ liệu nhị phân native `AmiBroker/EOD/*.dat` của FireAnt MetaKit và các file `.csv`, `.xlsx`, `.xls`)

---

## 1. Cây Thư Mục Hiện Tại

```text
d:\Antigravyti\Kiemcom_chungkhoan\
├── .env                            # Cấu hình biến môi trường bảo mật (GEMINI_API_KEY...)
├── .gitignore                      # Loại trừ .env, __pycache__/, *.pyc, tools/, *.bat, exports/, reports/
├── .streamlit\                     # Cấu hình giao diện Streamlit Server
│   └── config.toml                 # Cấu hình Dark Theme chuẩn (tương phản cao, chữ sáng rõ nét)
├── config.py                       # Cấu hình hằng số định lượng, từ điển ánh xạ cột, chú giải VSA & chế độ Local/Cloud
├── app.py                          # Giao diện WebApp Streamlit (5 Bước SOP + Responsive Mobile/iPhone)
├── run_daily_scan.py               # Script quét tín hiệu hàng ngày & tự động bắn cảnh báo Telegram / Email DOCX
├── requirements.txt                # Danh sách thư viện phụ thuộc (streamlit, pandas, numpy, plotly, openpyxl, gdown, ...)
├── project_status.md               # Tài liệu tổng hợp hiện trạng kiến trúc, dữ liệu, tính năng & Hướng dẫn sử dụng
├── quy_trinh_khai_thac_co_phieu.md # Tài liệu Quy trình khai thác & Giao dịch định lượng SOP chuẩn hóa 5 Bước
├── scripts\                        # Thư mục script tiện ích vận hành
│   └── sync_eod_to_drive.py        # Đóng gói FireAnt EOD (4,657 files) thành eod_latest.zip lên Google Drive cho Cloud
├── start_remote.bat                # Script 1-Click khởi động server Streamlit & kích hoạt Cloudflare Tunnel truy cập từ xa
├── run_local.bat                   # Script 1-Click khởi động ứng dụng chạy nội bộ (Local) & tự mở trình duyệt
├── tools\                          # Thư mục công cụ tiện ích
│   └── cloudflared.exe             # Binary Cloudflare Tunnel tạo đường truyền HTTPS bảo mật ra Internet
├── data\                           # Thư mục lưu trữ dữ liệu người dùng cục bộ
│   ├── watchlist.json              # Danh sách cổ phiếu theo dõi nhanh (Quick Watchlist)
│   ├── portfolio_positions.csv     # Sổ ghi nhận và quản lý các vị thế thực tế (Portfolio Tracker)
│   ├── pending_evaluations.json    # Hàng đợi các phân tích chờ tự động kiểm chứng hiệu quả T+10..T+20
│   └── resilient_watchlist.json    # Danh mục theo dõi động T+5 cổ phiếu đề kháng & dẫn sóng
└── src\
    ├── __init__.py                 # Khởi tạo package src
    ├── data_loader.py              # Đọc, giải mã nhị phân .dat / CSV / Excel, chuẩn hóa & gộp dữ liệu W1
    ├── vsa_engine.py               # Động cơ VSA (SOS, LPS, Test Cung, NS, ND, UT, EVR-D, EVR-A, Vol Slope) & VCP
    ├── relative_strength.py        # Chỉ báo Mansfield RS (52 tuần) & Thuật toán dò đáy sớm so với VN-Index
    ├── orderflow.py                # Phân tích Cung Cầu (Bid/Ask), Volume Delta, CVD, Phân kỳ CVD & Khối ngoại
    ├── screener.py                 # Bộ máy quét toàn thị trường (4 bộ Screener chuyên biệt + Lọc ngày quá khứ)
    ├── early_bottom_scanner.py     # Module xuất trực tiếp bộ lọc cổ phiếu tạo đáy trước VN-Index
    ├── resilient_scanner.py        # Module Tầm Soát Cổ Phiếu Kháng Thị Trường & Dẫn Sóng (Resilient Leaders)
    ├── backtest_engine.py          # Động cơ Backtesting & Thống kê Xác suất (T+5, T+10, T+20, Win Rate, R:R)
    ├── risk_manager.py             # Công cụ Tính toán Quy mô Lệnh (Position Sizing) & Quản trị Rủi ro VSA
    ├── signal_generator.py         # Bộ máy Khuyến Nghị Định Lượng & Chấm Điểm Confluence Score (0-100đ)
    ├── watchlist_manager.py        # Quản lý Watchlist & Quick Switcher lưu trữ JSON bền vững
    ├── market_regime.py            # Báo cáo Sức Khỏe Thị Trường, Đếm Ngày Phân Phối (25P) & Đèn Giao Thông
    ├── portfolio_tracker.py        # Quản lý Danh mục Vị thế Mở, Tính Lãi/Lỗ Tự Động & Cảnh Báo TP/SL
    ├── sector_rotation.py          # Bản Đồ Xoay Vòng Dòng Tiền Ngành & Ma Trận RRG (Relative Rotation Graph)
    ├── candle_reader.py            # Bóc Tách Cấu Trúc Nến Hằng Ngày, Đo Lường Nỗ Lực vs Kết Quả (Bar-by-Bar)
    ├── ai_narrator.py              # Bộ điều phối Hybrid & Tích hợp Widget Streamlit + nút gửi Email DOCX
    ├── notifier.py                 # Module gửi thông báo tự động đa kênh (Telegram Bot API & SMTP Gmail)
    ├── batch_exporter.py           # Pipeline chạy tự động phân tích Đa Tác Nhân hàng loạt & xuất .MD/.CSV/.ZIP
    ├── cloud_sync.py               # Đồng bộ & giải nén FireAnt EOD (eod_latest.zip) từ Google Drive trên Streamlit Cloud
    ├── confluence_matrix.py        # Tổng Hợp Hội Tụ Đa Bộ Lọc (DK, VSA, TD, NN, MA) & gắn cờ Veto Flags
    ├── daily_autopilot.py          # Hệ thống Auto-Pilot cuối ngày: Phễu 3 tầng, Batch & Tờ Trình Ngày Mai
    ├── knowledge_base\             # Phân hệ Tri Thức Kế Thừa & Playbook Tự Động (Auto-Auditing Knowledge)
    │   ├── __init__.py             # Khởi tạo package knowledge_base
    │   ├── playbook_cases.json     # Kho lưu trữ ca mẫu chuẩn (5 ca Thành Công, 3 ca Bẫy Giá Thất Bại)
    │   └── auto_playbook_auditor.py # Module Tự Động Kiểm Chứng T+10..T+20 & Đóng Gói Tri Thức Mới
    └── agents\                     # Phân hệ Đa Tác Nhân (Multi-Agent System - Plug-and-Play)
        ├── __init__.py             # Khởi tạo package agents
        ├── base_agent.py           # Abstract Base Class định nghĩa giao thức run(input_data) -> dict
        ├── agent_quant_diagnostician.py # Agent 1: Chẩn đoán Số liệu & Trích xuất Fact Sheet (Thuần số học)
        ├── agent_wyckoff_strategist.py  # Agent 2 & 3: Chiến Lược Gia Wyckoff & Phản Biện Rủi Ro (Dual-View)
        └── agent_executive_reporter.py  # Agent 4: Giám Đốc Điều Hành, Khóa 4 Tham Số Giao Dịch & Render DOCX/MD
```

---

## 1.1. SƠ ĐỒ HÀNH TRÌNH GIAO DỊCH TUẦN TỰ 5 BƯỚC (5-STEP SOP WORKFLOW)

```text
🚦 BƯỚC 1: Thị Trường & Ngành (Market & Sector Macro)
  ├── Sub-tab 1: 🚦 Trạng Thái VN-Index & Phân Bổ NAV (Đèn giao thông, Ngày phân phối 25P, % CP > MA20/MA50)
  └── Sub-tab 2: 🗺️ Xoay Vòng Dòng Tiền 13 Nhóm Ngành (RRG RS-Ratio vs RS-Momentum, Leading/Improving)
       │
       ▼
🎯 BƯỚC 2: Tầm Soát Dẫn Sóng (Screening & Leadership - 6 Bộ Lọc Tinh Hoa)
  ├── Sub-tab 1: 🛡️ Đề Kháng & Radar T+5 (Cổ phiếu giữ nền khi VNI đỏ, Kiểm chứng Bứt phá vs Bán bù)
  ├── Sub-tab 2: 🎯 Quét Tín Hiệu VSA - VCP (LPS sau SOS, Test Cung, No Supply, EVR-A + 3 cột chất lượng nền)
  ├── Sub-tab 3: 🏆 Cổ Phiếu Tạo Đáy Trước VN-Index (Dừng rơi trước VNI >= 3 phiên)
  ├── Sub-tab 4: 🌊 Khối Ngoại Mua Ròng & Cầu Chủ Động Tuần (CVD & Delta tích lũy dương)
  ├── Sub-tab 5: 📈 Cổ Phiếu Nằm Trên MA100 & MA200 (Stage 2 Uptrend Minervini & Weinstein)
  └── Sub-tab 6: 🧩 Tổng Hợp Hội Tụ (Confluence Matrix đa nguồn, Veto Flags, đẩy Watchlist & Batch)
       │
       ▼
🔬 BƯỚC 3: Phân Tích Đa Tầng & AI (Deep-Dive & AI Multi-Agent)
  ├── Sub-tab 1: 📊 Biểu Đồ 4 Tầng D1 & Điểm Confluence (Nến-VCP-VSA, Mansfield RS, Khối Ngoại, CVD)
  ├── Sub-tab 2: ⏱️ Đa Khung Thời Gian W1 vs D1 (Bảo vệ lưng W1, Điểm vào D1)
  ├── Sub-tab 3: 🔍 Soi Nến Bar-by-Bar & AI Wyckoff Multi-Agent (Hội đồng 4 Agent & Playbook T+10..T+20)
  └── Sub-tab 4: ⚡ Chạy Hàng Loạt Danh Mục (Batch Multi-Agent & Fact Sheet Exporter .MD/.CSV/.ZIP)
       │
       ▼
🛡️ BƯỚC 4: Đi Tiền & Rủi Ro (Position Sizing & Risk Management)
  ├── Sub-tab 1: 🧮 Định Cỡ Vị Thế & Kế Hoạch 4 Bước (Tính lô chẵn 100 CP theo rủi ro <= 1.5% NAV)
  └── Sub-tab 2: 🎯 Kiểm Thử & Xác Suất Lịch Sử (Backtest Engine Win Rate %, TP1/TP2/SL)
       │
       ▼
💼 BƯỚC 5: Sổ Lệnh Thực Chiến (Portfolio Tracking & Watchlist)
  ├── Sub-tab 1: 💼 Sổ Lệnh & Vị Thế Thực Tế (Tự động tính PnL & Cảnh báo chạm TP1/TP2/SL)
  └── Sub-tab 2: ⭐ Quản Lý Danh Mục Theo Dõi (Watchlist Manager)
```

---

## 2. Danh Sách Các Hàm / Cấu Trúc Chính Trong Từng File

### 2.1. `config.py` — Cấu Hình Hệ Thống & Tham Số Định Lượng
| Tên Biến / Cấu Trúc | Vai Trò & Nghiệp Vụ |
| :--- | :--- |
| `DATA_DIR` | Đường dẫn mặc định tới kho dữ liệu `Path(r"D:\Du lieu FireAnt")`. |
| `DEFAULT_BENCHMARK`, `BENCHMARK_CANDIDATES` | Chỉ số tham chiếu mặc định (`VNINDEX`) và danh sách tên file thay thế (`VNINDEX`, `^VNINDEX`, `VNI`, `VN-INDEX`). |
| `COLUMN_ALIASES` | Từ điển ánh xạ tên cột linh hoạt (không phân biệt hoa/thường, tiếng Việt có dấu/không dấu, tiếng Anh) về 11 cột chuẩn. |
| `VSA_LOOKBACK`, `SPREAD_WIDE`, `SPREAD_NARROW`, `VOL_HIGH`, `VOL_ULTRA`, `VOL_DRYUP` | Bộ ngưỡng định lượng VSA: Chu kỳ MA20 (`20`), Spread rộng (`> 1.3`), Spread hẹp (`< 0.8`), Vol bùng nổ (`> 1.5`), Vol cực đại (`> 1.8`), Vol cạn kiệt (`< 0.75`). |
| `VCP_LOOKBACK`, `VCP_SWING_WINDOW`, `VCP_MIN_CONTRACTIONS`, `VCP_FINAL_VOL_RATIO` | Bộ tham số nhận diện mẫu hình VCP (Mark Minervini): Khung 90 phiên, cửa sổ đỉnh/đáy cục bộ 4 phiên, tối thiểu 2 nhịp co hẹp (`T1 > T2 > T3`), Vol nhịp cuối `< 0.70x MA50`. |
| `MANSFIELD_LOOKBACK_DAYS`, `MANSFIELD_LOOKBACK_WEEKS` | Chu kỳ đường trung bình cơ sở cho Mansfield RS: `252` phiên trên khung Ngày (D1) và `52` tuần trên khung Tuần (W1). |
| `VSA_SIGNAL_CONFIG` | Từ điển cấu hình hiển thị (ký hiệu viết tắt, màu sắc, loại mũi tên trên biểu đồ và mô tả học thuật Wyckoff chi tiết) cho bộ 12 tín hiệu VSA chuẩn: `LPS (Sau SOS)`, `SOS / Breakout`, `Spring (Rũ bỏ đáy)` (`SPRING`, `#a855f7`), `Test Spring (Kiểm định)` (`TEST-SP`, `#14b8a6`), `Buying Climax (Mua cao trào)` (`BC`, `#ea580c`), `Test Cung`, `No Supply`, `No Demand (Tăng thiếu cầu)` (`ND`), `Stopping Volume`, `Upthrust / Climax`, `EVR - Phân phối ngầm (Dumping)` (`EVR-D`), `EVR - Hấp thụ cung (Absorption)` (`EVR-A`). |

---

### 2.2. `src/data_loader.py` — Tải, Giải Mã Nhị Phân & Chuẩn Hóa Dữ Liệu
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `map_columns(df)` | `df: pd.DataFrame` | `pd.DataFrame` | Tự động nhận diện và đổi tên các cột bất kỳ từ file CSV/Excel về tên cột chuẩn của hệ thống. |
| `standardize_dataframe(df)` | `df: pd.DataFrame` | `pd.DataFrame` | Chuẩn hóa định dạng ngày (`YYYYMMDD`, `YYYY-MM-DD`, `DD/MM/YYYY`), làm sạch số học, kiểm tra tính hợp lệ OHLC (`high >= max`, `low <= min`), sắp xếp tăng dần theo thời gian, tính `foreign_net`, `foreign_net_cum`, `foreign_net_val`. |
| `_read_amibroker_dat_raw(file_path, tail_records)` | `file_path: Path`, `tail_records: Optional[int]` | `Optional[np.ndarray]` | Giải mã trực tiếp file nhị phân 32-byte/record (`<2I6f`) của FireAnt MetaKit bằng `numpy.frombuffer`. Hỗ trợ đọc nhảy `seek` chỉ lấy `tail_records` bản ghi cuối để tăng tốc độ I/O gấp nhiều lần khi quét 1,546 mã. |
| `_load_from_amibroker_eod(symbol, data_dir, max_bars, include_orderflow)` | `symbol: str`, `data_dir: Path`, `max_bars: Optional[int]`, `include_orderflow: bool` | `Optional[pd.DataFrame]` | Tự động ghép nối 3 nguồn nhị phân của FireAnt EOD theo ngày: Giá & KL (`stock/{SYM}.dat`), Khối ngoại (`foreign/{SYM}_NN.dat`), và Cung cầu (`supplydemand/{SYM}_CC.dat`). Hỗ trợ cờ `include_orderflow=False` để bỏ qua đọc `_NN`/`_CC` khi chỉ lọc giá/khối lượng. |
| `scan_available_symbols(data_dir, use_cache)` | `data_dir: Path`, `use_cache: bool` | `Dict[str, Path]` | Quét và lưu bộ nhớ đệm (`_SYMBOLS_CACHE`) danh sách toàn bộ mã cổ phiếu và chỉ số hiện có trong `DATA_DIR` (1,546 mã). |
| `load_stock_data(symbol_or_path, data_dir, max_bars, include_orderflow)` | `symbol_or_path: Union[str, Path]`, `data_dir: Path`, `max_bars: Optional[int]`, `include_orderflow: bool` | `Optional[pd.DataFrame]` | Hàm giao tiếp chính để tải dữ liệu 1 mã cổ phiếu hoặc chỉ số với tốc độ tra cứu đường dẫn $O(1)$. |
| `resample_weekly(df)` | `df: pd.DataFrame` | `pd.DataFrame` | Gộp dữ liệu từ khung Ngày (`D1`) sang khung Tuần (`W-FRI`): `open=first`, `high=max`, `low=min`, `close=last`, và cộng tổng (`sum`) cho toàn bộ các cột khối lượng/giá trị dòng tiền. |

---

### 2.3. `src/vsa_engine.py` — Động Cơ VSA Wyckoff & Mẫu Hình VCP
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `_calc_volume_linear_slope(vols)` | `vols: np.ndarray` | `float` | Tính hệ số góc hồi quy tuyến tính chuẩn hóa (Normalized Linear Regression Slope) của khối lượng giao dịch để xác nhận xu hướng Vol dốc xuống (`slope < 0`) trong nhịp rũ LPS và các vòng co hẹp VCP. |
| `analyze_vsa(df, lookback)` | `df: pd.DataFrame`, `lookback: int = 20` | `pd.DataFrame` | Tính toán `spread`, `spread_ma`, `spread_ratio`, `close_pos`, `vol_ma20`, `vol_ma50`, `vol_ratio`, `vol_slope_5`, `rolling_high_60`. Tính toán các mốc Đỉnh Tháng (`high_20`), Đỉnh Quý (`high_60`), Đỉnh 52 Tuần (`high_250`), Khoảng cách % (`dist_high_20_pct`, `dist_high_60_pct`, `dist_high_52w_pct`) và cờ logic Vượt Đỉnh (`is_breakout_20`, `is_breakout_60`, `is_breakout_52w`). Nhận diện đầy đủ 12 tín hiệu VSA gồm `Spring (Rũ bỏ đáy)`, `Test Spring (Kiểm định)`, `Buying Climax (Mua cao trào)`, `No Demand (ND)`, phân tách bối cảnh vị trí `EVR-D (Phân phối ngầm tại đỉnh)` vs `EVR-A (Hấp thụ cung tại nền)`, và nâng cấp chuỗi `SOS -> Pullback Vol dốc xuống -> LPS (Sau SOS)`. |
| `detect_sos_lps_sequence(df, lookback, min_pullback_bars, max_pullback_bars, return_details)` | `df: pd.DataFrame`, `lookback: int = 10`, `return_details: bool = False` | `Union[bool, Dict]` | Kiểm tra chuyên sâu chuỗi hành động giá **SOS -> Pullback cạn cung & Vol Slope âm -> LPS**: duyệt ngược tìm phiên SOS gần nhất, tính đáy hiệu dụng (bù cả Gap-up), kiểm tra giữ hỗ trợ thân SOS (`>= 35%`), xác nhận độ dốc khối lượng âm (`vol_slope < 0`) hoặc cạn kiệt sâu và phiên hiện tại cạn cung/rút chân. |
| `_find_swing_points(highs, lows, window)` | `highs: np.ndarray`, `lows: np.ndarray`, `window: int = 4` | `Tuple[List[int], List[int]]` | Tìm danh sách vị trí các đỉnh cục bộ (Swing Highs) và đáy cục bộ (Swing Lows) để phục vụ thuật toán VCP. |
| `detect_vcp_multi_stage(df, lookback, swing_window)` | `df: pd.DataFrame`, `lookback: int = 90`, `swing_window: int = 4` | `Dict[str, Any]` | Nhận diện mẫu hình **Volatility Contraction Pattern (VCP)** đa giai đoạn: đo độ sâu từng nhịp rũ $T_1, T_2, T_3...$, kiểm tra quy luật thu hẹp dần (`T1 > T2 > T3`), xác nhận cạn cung ở nhịp cuối (`vol < 0.7x MA50` & `final_vol_slope < 0`), trả về `pivot_price`, `distance_to_pivot_pct` và tọa độ vẽ đường viền lên biểu đồ. |

---

### 2.4. `src/relative_strength.py` — Mansfield RS & Dò Đáy Sớm Trước VN-Index
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `load_benchmark_data(data_dir, benchmark_symbol)` | `data_dir: Path`, `benchmark_symbol: Optional[str]` | `Optional[pd.DataFrame]` | Tự động tìm và tải dữ liệu lịch sử chỉ số `VNINDEX` (lưu cache `_BENCHMARK_CACHE` giúp tăng tốc khi quét hàng loạt). |
| `calculate_mansfield_rs(stock_df, benchmark_df, timeframe, ma_period)` | `stock_df: pd.DataFrame`, `benchmark_df: Optional[pd.DataFrame]`, `timeframe: str = "D1"` | `pd.DataFrame` | Đồng bộ ngày giao dịch giữa cổ phiếu và `VNINDEX`, tính $RP = (\text{Close}_{stock} / \text{Close}_{index}) \times 100$ và $\text{Mansfield RS} = ((RP / \text{SMA}(RP, N)) - 1) \times 100$. Phân loại trạng thái sức mạnh dòng tiền. |
| `find_market_bottom(index_df, window)` | `index_df: pd.DataFrame`, `window: int = 30` | `pd.Timestamp` | Xác định ngày tạo đáy thấp nhất (`low.idxmin()`) của `VN-Index` trong khung quan sát `window` phiên gần nhất. |
| `analyze_stock_lead_bottom(stock_df, index_bottom_date, window, max_lead_bars)` | `stock_df: pd.DataFrame`, `index_bottom_date: pd.Timestamp`, `window: int = 30` | `Dict[str, Any]` | So sánh ngày tạo đáy cục bộ (Local Trough) của cổ phiếu so với ngày tạo đáy của `VN-Index` theo số phiên giao dịch thực tế (`lead_sessions`), tính `% Bật tăng tại đáy VNI` (`resilience_pct`), kiểm tra điều kiện giữ vững đáy (`holds_bottom`) và phân loại: `🔥 Siêu Cổ Phiếu (Tạo đáy trước >= 3P)`, `💪 Khỏe hơn thị trường`, `⚖️ Đồng pha VN-Index`, `⚠️ Yếu (Dò đáy sau)`. |

---

### 2.5. `src/orderflow.py` — Dòng Tiền Chủ Động (Orderflow), CVD & Khối Ngoại
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `analyze_orderflow(df, divergence_window)` | `df: pd.DataFrame`, `divergence_window: int = 10` | `pd.DataFrame` | Tính toán `bid_ask_imbalance`, `bid_ask_ratio`, `volume_delta` (sử dụng `bid_vol - ask_vol` thực tế từ file `_CC.dat`, hoặc nội suy từ vị trí đóng cửa nến nếu thiếu), `cvd` (Cumulative Volume Delta) và phát hiện **Phân kỳ Dương/Âm giữa Giá và CVD** (`cvd_bullish_div`, `cvd_bearish_div`). |
| `get_latest_orderflow_summary(df)` | `df: pd.DataFrame` | `Dict[str, Any]` | Trích xuất bản tóm tắt nhanh trạng thái Cung Cầu, CVD và Khối ngoại tại phiên giao dịch mới nhất để hiển thị lên thẻ Metric. |

---

### 2.6. `src/screener.py` & `src/early_bottom_scanner.py` — Bộ Máy Tầm Soát Thị Trường (4 Bộ Screener + Lọc Quá Khứ)
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `_resolve_as_of_window(data_dir, as_of_date, base_max_bars)` | `data_dir`, `as_of_date: Optional[str]`, `base_max_bars: int` | `Tuple[Optional[pd.Timestamp], Optional[int], Optional[pd.DataFrame]]` | Chuẩn hóa mốc thời gian **Ngày khai thác trong quá khứ (`as_of_date`)**, tự động tính số phiên cần đọc và cắt dữ liệu `VNINDEX` đúng tại ngày được chọn để tái lập chính xác trạng thái thị trường tại phiên đó. |
| `run_market_screener(...)` | `data_dir`, `lookback_signal_bars=3`, `min_mansfield_rs=0.0`, `require_vcp=True`, `signal_filter="Tất cả"`, `breakout_filter="Tất cả"`, `as_of_date=None` | `pd.DataFrame` | **Screener 1 (Hội tụ VSA + VCP + Mansfield RS + Vị Thế Đỉnh):** Lọc cổ phiếu xuất hiện tín hiệu VSA (`LPS`, `SOS`, `Test Spring`, `Spring`, `Test Cung`, `No Supply`, `EVR-A`...) và tích hợp bộ lọc Vị thế đỉnh 8 tùy chọn (Vượt Đỉnh 52W / ATH, Vượt Đỉnh Quý 60P, Vượt Đỉnh Tháng 20P, Tiệm cận đỉnh <= 5%, <= 10%, <= 3%). Hiển thị đầy đủ 3 cột khoảng cách đỉnh: `% Cách Đỉnh 52W`, `% Cách Đỉnh Quý (60P)`, `% Cách Đỉnh Tháng (20P)` và nhãn trực quan `Vị Thế Đỉnh`. |
| `run_weekly_foreign_and_demand_screener(...)` | `data_dir`, `window_mode="5_sessions"`, `filter_mode="both"`, `sort_by`, `as_of_date=None` | `pd.DataFrame` | **Screener 2 (Khối Ngoại Mua Ròng Tuần & Cầu Chủ Động):** Tổng hợp giá trị/khối lượng Nước ngoài mua ròng và Cầu chủ động ròng (`Đặt Mua - Đặt Bán`) trong tuần tính đến ngày khai thác `as_of_date`. |
| `run_early_reversal_screener(...)` | `data_dir`, `window=30`, `min_lead_sessions=1`, `require_holds_bottom=True`, `sort_by`, `as_of_date=None` | `pd.DataFrame` | **Screener 3 (Cổ Phiếu Tạo Đáy Trước VN-Index):** Quét toàn bộ thị trường tìm các cổ phiếu tạo đáy trước `VN-Index` (`lead_sessions >= 1`), không thủng lại đáy tính đến ngày khai thác `as_of_date`. |
| `run_ma100_ma200_screener(...)` | `data_dir`, `filter_condition="both"`, `vsa_filter="Tất cả"`, `breakout_filter="Tất cả"`, `min_avg_volume=100000`, `sort_by`, `as_of_date=None`, `max_scan_stocks=None` | `pd.DataFrame` | **Screener 4 (Cổ Phiếu Đóng Cửa Trên Đường MA100 & MA200 & Vượt Đỉnh):** Lọc các cổ phiếu có `Close > MA100` và `Close > MA200` (hoặc Uptrend chuẩn `Giá > MA50 > MA100 > MA200` / vừa Breakout vượt MA100 & MA200). Tích hợp toàn diện bộ lọc vị thế đỉnh `breakout_filter` 8 tùy chọn, hiển thị 3 cột `% Cách Đỉnh 52W`, `% Cách Đỉnh Quý (60P)`, `% Cách Đỉnh Tháng (20P)` và hỗ trợ sắp xếp theo khoảng cách đỉnh. |

---

### 2.7. `app.py` — Giao Diện Dashboard Đa Tầng (Streamlit)
| Tên Hàm | Vai Trò Hiển Thị |
| :--- | :--- |
| `load_and_analyze_full(...)` | Hàm cache (`@st.cache_data`) thực thi toàn bộ pipeline phân tích trên cả 2 khung thời gian `D1` và `W1` cho mã cổ phiếu đang chọn, hỗ trợ cắt dữ liệu theo `as_of_date` (xem lại quá khứ). |
| `render_recommendation_card(...)` | Hiển thị **Thẻ Khuyến Nghị & Phiếu Lệnh Kỹ Thuật Tổng Hợp** tại đầu Tab 1: Action Badge, Confluence Score (0 - 100), 3 Thẻ Metric Mức giá Hành động (Entry, SL theo LPS, TP1 theo tỷ lệ 1:2), Checklist 5 tiêu chuẩn và đoạn văn bản tóm tắt nhận định dứt khoát. |
| `build_multi_layer_chart(...)` | Dựng biểu đồ tương tác 4 tầng bằng `Plotly`: **(1)** Nến OHLC + MA20/MA50 + Mũi tên 9 tín hiệu VSA (`LPS`, `SOS`, `TEST`, `NS`, `ND`, `SV`, `UT`, `EVR-D`, `EVR-A`) + Đường viền VCP & Pivot, **(2)** Volume màu theo nến + MA20 Vol, **(3)** Mansfield RS + Đường 0, **(4)** Khối ngoại Mua/Bán ròng (Bar) + Đường lũy kế CVD (Line trục phụ). |
| `render_metric_dashboard(...)` | Hiển thị 4 thẻ Metric tổng hợp nhanh: Giá & VSA (phân biệt màu xanh cho tín hiệu Mua và màu cam/đỏ cho cảnh báo `ND`, `EVR-D`, `UT`), Cấu trúc VCP & Khoảng cách Pivot, Sức mạnh Mansfield RS, và Dòng tiền Orderflow/CVD/Khối ngoại. |
| `render_risk_management_tool(...)` | Hiển thị Công cụ Tính toán Quy mô Lệnh & Quản trị Rủi ro (Position Sizing & Kế hoạch giải ngân/chốt lời 4 bước) ngay dưới biểu đồ Đa tầng ở Tab 1. |
| `render_vsa_legend_box()` | Hộp chú giải học thuật Wyckoff chi tiết cho đầy đủ 9 nhãn VSA (`LPS`, `SOS`, `TEST`, `NS`, `ND`, `SV`, `UT`, `EVR-D`, `EVR-A`). |
| `main()` | Quản trị bố cục Sidebar, bộ chọn **📅 Ngày khai thác (Quá khứ)** và **11 Tab chức năng chính** của ứng dụng. |

---

### 2.8. `src/signal_generator.py` — Bộ Máy Khuyến Nghị Định Lượng & Chấm Điểm Confluence Score
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `generate_stock_recommendation(df, symbol, vcp_info)` | `df: pd.DataFrame`, `symbol: str`, `vcp_info: Optional[Dict]` | `Dict[str, Any]` | Tổng hợp toàn bộ dữ liệu đa chiều (MA Trend, VSA Signals, Mansfield RS, Khối ngoại, CVD, Vol Slope, VCP Contraction, Vị thế đỉnh 52 tuần), chấm điểm **Confluence Score (0 - 100 điểm)** theo 6 tiêu chuẩn khắt khe (bao gồm tiêu chí thưởng tối đa 5 điểm cho **6. Vị Thế Đỉnh 52W / Blue Sky Expansion**), đưa ra Khuyến nghị dứt khoát (`MUA MẠNH`, `MUA THĂM DÒ`, `THEO DÕI`, `CẢNH BÁO HẠ TỶ TRỌNG`, `BÁN`), tính 3 mức giá hành động (`Entry`, `Stop Loss theo LPS`, `Take Profit TP1 1:2`) và tự động nhận diện bối cảnh **Vùng Bầu Trời Xanh (Blue Sky Expansion)** trong nhận định tiếng Việt. |
| `generate_next_session_triggers(df, symbol, current_rec, risk_metrics)` | `df`, `symbol`, `current_rec`, `risk_metrics` | `Dict[str, Any]` | Sinh **Kịch Bản Hành Động Phiên Kế Tiếp (Next-Session Forward Triggers)** gồm 3 nhánh: Mua Vượt Đỉnh (Breakout kèm Vol cả ngày >= 1.35x & mốc trước 11h30 >= 0.60x), Mua Kiểm Định (Pullback Test đảm bảo `pullback_high <= close_now` kể cả khi dưới MA20), và Hủy Lệnh/Đứng Ngoài. Tự động phân nhánh riêng cho **Chỉ số (`VNINDEX`/`VN30`)** (lấy lại Pivot swing low, giằng co `< 0.75x` kèm độ rộng VN30, hủy nhịp hồi nếu thủng Pivot kèm Vol `>= 1.0x`) và trạng thái **Phòng Thủ**. |

---

### 2.9. `src/backtest_engine.py` — Động Cơ Backtesting & Thống Kê Xác Suất Định Lượng
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `_detect_historical_vcp_breakouts(df)` | `df: pd.DataFrame` | `np.ndarray (bool)` | Nhận diện các phiên bùng nổ thoát nền co hẹp **VCP Breakout** trên toàn bộ chuỗi thời gian lịch sử. |
| `backtest_single_symbol(df, target_signals, stop_loss_pct, take_profit_1, take_profit_2, horizons, ...)` | `df`, `target_signals=("LPS (Sau SOS)", "VCP Breakout")`, `stop_loss_pct=5.0`, `take_profit_1=7.0`, `take_profit_2=15.0`, `horizons=(5, 10, 20)` | `pd.DataFrame` | Quét lịch sử giá 34 cột chuẩn, bắt các phiên xuất hiện `LPS (Sau SOS)` hoặc `VCP Breakout` (kèm điều kiện `Mansfield RS > 0`), mô phỏng đường đi giá theo trình tự thời gian (Path-Dependent) để đo xác suất chạm `TP1`, `TP2`, dính `SL` tại `T+5`, `T+10`, `T+20`. |
| `aggregate_backtest_metrics(trades, horizons)` | `trades: Union[pd.DataFrame, List]`, `horizons=(5, 10, 20)` | `Dict[int, Dict]` | Tính toán `Win Rate (%)`, xác suất chạm `TP1`/`TP2`/`SL`, `Avg Win`, `Avg Loss`, tỷ lệ thực tế `Realized R:R = Avg Win / |Avg Loss|`, `Expectancy (%)` và `Profit Factor` cho từng mốc `T+5`, `T+10`, `T+20`. |
| `run_portfolio_backtest(...)` | `data_dir`, `target_signals`, `stop_loss_pct`, `take_profit_1`, `take_profit_2`, `horizons` | `pd.DataFrame` | Chạy Backtest đa mã trên danh mục cổ phiếu thanh khoản cao toàn thị trường để thống kê xác suất mẫu lớn. |

---

### 2.10. `src/risk_manager.py` — Công Cụ Tính Toán Quy Mô Lệnh & Quản Trị Rủi Ro VSA
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `suggest_sl_from_vsa(df, entry_price, max_sl_pct=8.0)` | `df: pd.DataFrame`, `entry_price: Optional[float]` | `Dict[str, Any]` | Tự động dò đáy cây nến `LPS (Sau SOS)` gần nhất (hoặc nến `Test Cung`/`SOS` / đáy Swing 5 phiên) trừ biên độ đệm an toàn để gợi ý mức giá cắt lỗ kỹ thuật, khống chế tối đa không quá `-8.0%`. |
| `calculate_position_size(nav, risk_per_trade_pct, entry_price, stop_loss_price, max_portfolio_alloc_pct, lot_size=100)` | `nav`, `risk_per_trade_pct=1.5`, `entry_price`, `stop_loss_price`, `max_portfolio_alloc_pct=25.0`, `lot_size=100` | `Dict[str, Any]` | Tính khối lượng cổ phiếu lô chẵn `100 CP` tối ưu theo mức chịu lỗ cố định (`% NAV`), khống chế trần phân bổ danh mục (`25% NAV`), tính mốc chốt lời `TP1 (1:2)` & `TP2 (1:3)` cùng số tiền lãi/lỗ (VNĐ) và Bảng kế hoạch giải ngân/chốt lời 4 bước. |

---

### 2.11. `src/watchlist_manager.py` — Quản Lý Watchlist & Quick Switcher
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `get_watchlist()` | Không | `List[str]` | Đọc danh sách mã cổ phiếu trong `data/watchlist.json` (tự động khởi tạo nếu chưa có). |
| `add_to_watchlist(symbol)` | `symbol: str` | `bool` | Thêm mã cổ phiếu vào danh sách theo dõi nhanh và lưu bền vững vào JSON. |
| `remove_from_watchlist(symbol)` | `symbol: str` | `bool` | Xóa mã cổ phiếu khỏi danh sách theo dõi nhanh và cập nhật file JSON. |

---

### 2.12. `src/market_regime.py` — Báo Cáo Sức Khỏe Thị Trường & Đèn Giao Thông
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `count_distribution_days(...)` | `index_df`, `window=25`, `min_drop_pct=-0.20`, `rebound_clear_pct=5.0` | `Dict[str, Any]` | Đếm số ngày phân phối của `VN-Index` theo William O'Neil (giảm $\ge 0.2\%$ kèm khối lượng tăng, xóa ngày sau 25 phiên hoặc khi giá tăng vượt đỉnh phân phối $\ge 5\%$). |
| `calculate_market_breadth(...)` | `data_dir`, `as_of_date=None`, `max_scan_stocks=100` | `Dict[str, Any]` | Đo độ rộng thị trường: Tính tỷ lệ `% Cổ phiếu > MA20`, `% Cổ phiếu > MA50`, `% Cổ phiếu > MA200`. |
| `analyze_market_regime(...)` | `data_dir`, `benchmark_symbol="VNINDEX"`, `as_of_date=None` | `Dict[str, Any]` | Phân loại trạng thái Đèn Giao Thông: **🟢 ĐÈN XANH** (Phân phối $\le 3$, MA50 $\ge 55\%$), **🟡 ĐÈN VÀNG** (Phân phối 4-5 ngày, MA50 $35\%-55\%$), **🔴 ĐÈN ĐỎ** (Phân phối $\ge 6$, VN-Index gãy MA50 hoặc MA50 $< 35\%$). |

---

### 2.13. `src/portfolio_tracker.py` — Quản Lý Vị Thế Thực Tế & Lãi Lỗ
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `get_open_positions()` | Không | `pd.DataFrame` | Lấy danh sách các vị thế đang nắm giữ (`OPEN`) từ file `data/portfolio_positions.csv`. |
| `add_position(...)` | `symbol`, `entry_price`, `shares`, `stop_loss`, `tp1`, `tp2`, `notes` | `Dict[str, Any]` | Ghi nhận một vị thế mua mới (tự sinh mã UUID và ngày giao dịch). |
| `close_position(...)` | `pos_id`, `close_price`, `close_date`, `notes` | `Dict[str, Any]` | Chốt lời/cắt lỗ vị thế, chuyển trạng thái sang `CLOSED` và lưu lại lịch sử. |
| `update_portfolio_pnl(...)` | `data_dir`, `as_of_date=None` | `Dict[str, Any]` | Tự động đọc giá đóng cửa FireAnt mới nhất, tính lãi/lỗ (VNĐ và %) và kích hoạt cảnh báo hành động khi giá chạm `TP1 (1:2)`, `TP2 (1:3)` hoặc dính `Stop Loss`. |

---

### 2.14. `src/sector_rotation.py` — Bản Đồ Xoay Vòng Dòng Tiền Ngành, Ma Trận RRG & Top Cổ Phiếu Dẫn Đầu
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `calculate_sector_breadth_and_rs(...)` | `data_dir`, `benchmark_symbol="VNINDEX"`, `as_of_date=None`, `lookback_bars=120` | `pd.DataFrame` | Phân tích 13 nhóm ngành trụ cột theo mô hình **Relative Rotation Graph (RRG)**: Đo sức mạnh `RS-Ratio` và đà gia tốc `RS-Momentum` (5 phiên) so với VN-Index, tính tỷ lệ cổ phiếu `> MA50` và phân loại 4 pha: **🟢 Dẫn Dắt (Leading)**, **🟡 Suy Yếu (Weakening)**, **🔴 Tụt Hậu (Lagging)**, **🔵 Cải Thiện (Improving)**. |
| `get_sector_top_stocks(...)` | `sector_name`, `data_dir`, `as_of_date=None` | `pd.DataFrame` | Trích xuất toàn bộ cổ phiếu thuộc nhóm ngành được chọn, sắp xếp theo thứ tự `Mansfield RS` giảm dần kèm nhãn nến VSA và % biến động. |
| `get_top_leaders_across_leading_sectors(...)` | `data_dir`, `as_of_date=None`, `top_n_sectors=3`, `top_n_stocks_per_sector=3`, `min_avg_vol=150_000` | `pd.DataFrame` | Quét toàn bộ cổ phiếu từ các nhóm ngành đang ở pha **🟢 Dẫn Dắt (Leading)** & **🔵 Cải Thiện (Improving)**, lọc thanh khoản $\ge 150.000$ CP/phiên, lấy Top mã có Mansfield RS cao nhất từng ngành và gộp thành bảng tổng hợp xếp hạng từ mạnh nhất đến yếu nhất. Đầy đủ các trường: `Mã CK`, `Ngành`, `Pha RRG Ngành`, `Giá Hiện Tại`, `% Biến Động`, `Khối Lượng`, `Tỷ Lệ Vol (Vol/MA20)`, `Mansfield RS`, `Tín Hiệu VSA (3P)`, `Close Pos`, `Vị Thế Đáy (Higher Low)`. |

---

### 2.15. `src/candle_reader.py` — Bóc Tách Hành Động Giá & Khối Lượng Hằng Ngày (Bar-by-Bar Reader)
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `_generate_vsa_narrative(...)` | `row`, `prev_row`, `spread_ratio`, `vol_ratio`, `close_pos`, `upper_wick_pct`, `lower_wick_pct`, `pct_change`, `vsa_short_sig=""` | `str` | Cây quyết định (Decision Tree) 6 cấp ưu tiên phân định rạch ròi, loại bỏ hoàn toàn xung đột văn bản: **Ưu tiên 1:** Đồng bộ tuyệt đối với nhãn VSA đã nhận diện (`TEST`, `SOS`, `NS`, `UT`, `LPS`, `SV`, `ND`, `EVR`); **Ưu tiên 2:** Bắt nến Bùng nổ Tăng / Đẩy giá mạnh (`pct_change >= 2%`, `vol_ratio >= 1.5x`, `close_pos >= 0.70`); **Ưu tiên 3:** Nến Áp lực Bán tháo / Giảm sâu; **Ưu tiên 4:** Bất thường Nỗ lực vs Kết quả (Effort vs Result); **Ưu tiên 5:** Từ chối giá qua Râu nến (Wick Rejection); **Ưu tiên 6:** Cạn kiệt Khối lượng (Dry-up); **Mặc định:** Vận động giằng co bình thường. |
| `get_market_breadth_stats(as_of_date, data_dir)` | `as_of_date=None`, `data_dir=None` | `Dict[str, Any]` | Quét nhanh 30 mã rổ `VN30_SYMBOLS` (có cache theo ngày `_VN30_BREADTH_CACHE`) để thống kê độ rộng: `total`, `advancing`, `declining`, `unchanged`, `declining_ge_2pct`. |
| `analyze_single_candle(...)` | `df: pd.DataFrame`, `target_idx: int = -1`, `symbol: str = ""`, `breadth_stats=None` | `Dict[str, Any]` | Bóc tách chi tiết cấu trúc vi mô của cây nến: Open, High, Low, Close, Thân, Râu, Close Position, Spread/Vol Ratio. Xử lý chuẩn xác nến **trần/sàn cứng (`High == Low`)**, tự động nhận diện cụm hấp thụ đa phiên **`ABS-CLUSTER`** sau Panic Bar và chẩn đoán **`TEST-PULLBACK`** (lùi kiểm tra cung kèm độ rộng VN30) cho mã chỉ số (`VNINDEX`, `VN30`). |
| `get_recent_candles_table(...)` | `df: pd.DataFrame`, `num_bars: int = 25` | `pd.DataFrame` | Trích xuất bảng dữ liệu chi tiết cho 25-30 phiên gần nhất, sắp xếp phiên mới nhất lên đầu bảng với đầy đủ **18 trường thông số**: hình học nến (Open, High, Low, Close, Spread, Vol, Thân, Râu), tỷ lệ so với MA20, nhãn VSA, diễn giải hành vi và **5 trường dòng tiền mở rộng**: `NN Mua Ròng (Tỷ)`, `Cầu Chủ Động (CVD Delta)`, `Mansfield RS`, `Cảnh Báo CVD` và `Vị Thế MA`. |
| `detect_failed_push_alert(...)` | `symbol, current_price, pct_change, current_vol, vol_ma20, is_morning_session=True` | `Optional[str]` | Phát hiện **Bẫy Kéo Giá / Râu Trên Trong Phiên (Failed Intraday Push Alert)**: khi phiên sáng kéo xanh (`>= +0.8%`) nhưng thanh khoản dưới `50%` định mức MA20 Vol, trả về cảnh báo không mua đuổi. |
| `check_intraday_push_risk(...)` | `df, symbol, current_price=None, pct_change=None, current_vol=None, is_morning_session=True` | `Optional[str]` | Kiểm tra Bull Trap Risk trên bối cảnh D1: kéo xanh `>= +1.0%`, Vol sáng `< 0.45x MA20`, kèm `close < ma20` hoặc có lịch sử râu trên dài (`>= 50%`) trong 3 phiên gần nhất. |

---

### 2.16. `src/ai_narrator.py` — Mô Hình Hybrid: Lõi Định Lượng Quy Tắc Nhanh + AI Diễn Giải Chuyên Sâu (Gemini)
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Chi Tiết |
| :--- | :--- | :--- | :--- |
| `prepare_context_summary(...)` | `df: pd.DataFrame`, `symbol: str = "CP"`, `lookback_bars: int = 5` | `Dict[str, Any]` | Tổng hợp nén dữ liệu chu kỳ 1 Tuần (5 phiên) hoặc 1 Tháng (20 phiên): Giá mở kỳ, giá hiện tại, % tăng/giảm ròng, biên độ co giãn Max/Min, tỷ lệ phiên tăng/giảm, tổng giá trị Nước ngoài mua/bán ròng, chỉ số Mansfield RS, vị thế các đường MA và danh sách toàn bộ các tín hiệu VSA xuất hiện trong chu kỳ. |
| `generate_ai_wyckoff_synthesis(...)` | `df: pd.DataFrame`, `symbol: str = "CP"`, `timeframe_mode: str = "1_week"`, `api_key: Optional[str] = None` | `str` | Tích hợp thư viện `google-generativeai` đọc biến môi trường `GEMINI_API_KEY`. Đóng vai trò Giám đốc Giao dịch Định lượng Wyckoff/VSA xuất bản báo cáo 3 phần chuẩn chỉ: **Phần 1:** Bản chất hành vi Smart Money; **Phần 2:** Kiểm định cung cầu giai đoạn cuối; **Phần 3:** Kế hoạch tác chiến & Vùng giá mua an toàn (Buy Zone, Stop Loss, Target, R:R). Tự động fallback mượt mà sang Lõi Quy Tắc Định Lượng khi chạy offline. |
| `render_ai_wyckoff_assistant_widget(...)` | `df: pd.DataFrame`, `symbol: str`, `key_prefix: str = "tab10"` | `None` | Widget giao diện Streamlit hiện đại: chọn chu kỳ 1 Tuần (5P) / 1 Tháng (20P), nút kích hoạt chạy và khung Callout Dark Fintech hiển thị báo cáo sắc sảo kèm lưu bộ nhớ đệm `session_state`. Tích hợp đồng bộ trên cả Tab 1 và Tab 10. |

---

### 2.17. `src/agents/` — Phân Hệ Đa Tác Nhân (Plug-and-Play Multi-Agent System)
| Tên Class / Tác Nhân | Vai Trò & Nghiệp Vụ Cốt Lõi | Đầu Vào / Đầu Ra |
| :--- | :--- | :--- |
| `BaseAgent` (`base_agent.py`) | Lớp cơ sở trừu tượng (Abstract Base Class) định nghĩa phương thức `run(input_data: dict) -> dict` cho toàn bộ các Agent trong hệ thống. | `input_data: dict` $\rightarrow$ `dict` |
| `QuantDiagnostician` (`agent_quant_diagnostician.py`) | **Agent 1 (Thuần số học):** Bóc tách Fact Sheet vi mô 100% động theo bất kỳ `symbol` và mốc `as_of_date` nào: lọc các phiên Shock Vol (`vol_ratio >= 1.5x`), Dry-up Vol (`vol_ratio <= 0.75x & spread_ratio <= 0.85x`), nhãn VSA, MA20/50/200, Đỉnh Tháng (`high_20`), Đỉnh Quý (`high_60`), Đỉnh 52 Tuần (`high_52w`), khoảng cách % đỉnh (`dist_high_52w_pct`), cờ bứt phá (`is_breakout_52w`), Mansfield RS, CVD, Khối ngoại lũy kế, chuỗi dòng tiền 5 phiên gần nhất (`daily_flow_timeline`), và **Phân kỳ Tạo Đáy 2 Sớm (`is_higher_low`, `is_hl_divergence`)** đối chiếu trực tiếp với VN-Index. Tuyệt đối không chứa câu từ cảm tính. | `df, symbol, lookback, as_of_date` $\rightarrow$ `fact_sheet: dict` |
| `WyckoffStrategist` (`agent_wyckoff_strategist.py`) | **Agent 2 & 3 (Gemini Cognitive Engine & Lõi Deterministic Offline):** Phân tích đa chiều gồm: **(1) Góc nhìn thuận:** Chỉ đích danh từng phiên nổ Vol, phiên cạn cung và bối cảnh tích lũy; nhận diện **Vị thế Vùng Bầu Trời Xanh (Blue Sky Expansion)** khi vượt đỉnh 52 tuần; tôn vinh **💎 Dấu ấn dòng tiền đỡ giá sớm (Higher Low Divergence)** khi giữ vững/nâng đáy trong lúc VN-Index thủng đáy; định vị chính xác mắt xích trong **Chu trình Sức Mạnh Wyckoff (Bullish Lifecycle)** (Hấp thụ $\rightarrow$ Spring $\rightarrow$ Test-SP $\rightarrow$ NS $\rightarrow$ SOS $\rightarrow$ JAC $\rightarrow$ LPS) kèm siết chặt điều kiện: chỉ gán SOS/LPS khi trong 1-3 phiên và giữ vững MA20, nhận diện sớm cảnh báo **Post-SOS Breakdown** (nếu SOS quá 5 phiên mà thủng MA20) hoặc **Failed Spring** (nếu đạp thủng đáy nến Spring); **(2) Góc nhìn phản biện (Devil's Advocate):** Đối chiếu Playbook; tìm râu trên dài, cản đỉnh cũ, phân kỳ CVD; đối soát mắt xích trong **Chu trình Phân Phối Wyckoff (Bearish Lifecycle)** (BC $\rightarrow$ EVR-D $\rightarrow$ Phân phối ngầm $\rightarrow$ UT $\rightarrow$ ND $\rightarrow$ Gãy hỗ trợ); bóc tách Volume Delta 2 phiên gần nhất để cảnh báo xả hàng $\ge 50\%$; chỉ ra điểm vi phạm kịch bản (Invalidation Trigger) và ngưỡng cắt lỗ. | `fact_sheet, api_key` $\rightarrow$ `bullish_analysis, risk_critique` |
| `ExecutiveReporter` (`agent_executive_reporter.py`) | **Agent 4 (Điều hành & Xuất bản):** Phân tách rạch ròi `MUA BỨT PHÁ (SOS)` vs `CHỜ NHỊP KIỂM ĐỊNH (LPS SAU SOS)`. Tự động tối ưu hóa Buy Zone lùi về trục MA20/50% thân SOS để đảm bảo tỷ lệ R:R theo TP1 luôn đạt $\ge 1.5 : 1$. **Khóa cứng duy nhất 1 mức Stop Loss** giữa Bảng Tham Số Giao Dịch Mục 1 và Mục 3 Risk Critic (khớp 100% `invalidation_price = sl_price`). Chuẩn hóa Header Báo cáo DOCX & Markdown sang chế độ Phòng Thủ khi khuyến nghị rơi vào cảnh báo hạ tỷ trọng. Tự động kích hoạt `AutoPlaybookAuditor.log_pending_analysis` lưu trữ vào `data/pending_evaluations.json`. Hỗ trợ xuất file `.md` và `.docx`. | `fact_sheet, strategist_output` $\rightarrow$ `plan, markdown_report, docx_bytes` |

---

### 2.18. `src/knowledge_base/` — Phân Hệ Tri Thức Kế Thừa & Playbook Tự Động (Auto-Auditing Knowledge)
| Tên Module / Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Cốt Lõi |
| :--- | :--- | :--- | :--- |
| `AutoPlaybookAuditor.log_pending_analysis(...)` | `symbol, date, entry_price, sl_price, tp1_price, tp2_price, recommendation, vsa_signals_context, cvd_context, fact_sheet, report_text` | `Dict[str, Any]` | Tự động ghi lại phân tích mới vào hàng đợi `data/pending_evaluations.json` ở chế độ ngầm (lưu đầy đủ bối cảnh nến VSA và timeline Orderflow CVD). |
| `AutoPlaybookAuditor.audit_historical_evaluations(...)` | `data_dir: Optional[Path] = None` | `Dict[str, Any]` | Quét tự động diễn biến giá sau `T+10..T+20` phiên: nếu chạm `TP1/TP2` $\rightarrow$ phân loại là `SUCCESSFUL_EXPANSION` ("Nổ SOS giữ được nền MA20 và bứt phá thành công"); nếu dính `Stop Loss` (đặc biệt sau SOS bị xả CVD âm $\ge 50\%$) $\rightarrow$ phân loại thành Ca Mẫu Bẫy Giá `CASE_POST_SOS_DISTRIBUTION_TRAP` ("Sau nến SOS nếu 2 phiên chỉnh bị xả CVD âm lớn hơn 50% thì xác suất bẫy giá lên tới 80%"). Duy trì giới hạn cân bằng tối đa **5 ca Thành Công** và **3 ca Bẫy Giá Thất Bại** (FIFO). |
| `AutoPlaybookAuditor.get_playbook_stats(...)` | Không | `Dict[str, Any]` | Thống kê số lượng ca thành công, ca bẫy giá thất bại, và số phân tích đang theo dõi trong hàng đợi. |
| `AutoPlaybookAuditor.get_playbook_prompt_context(...)` | Không | `str` | Trích xuất tri thức cô đọng từ các ca mẫu đã kiểm chứng để nhúng vào Prompt của Agent 2-3 (WyckoffStrategist). |
| `render_playbook_status_widget(...)` | `key_prefix: str = "tab10"` | `None` | Widget giao diện Streamlit tại Tab 10: hiển thị số lượng ca mẫu chuẩn (🟢 Thành Công, 🔴 Bẫy Giá Thất Bại, ⏳ Đang Theo Dõi) kèm Expander tra cứu bài học kinh nghiệm chi tiết. |

---

### 2.19. `src/resilient_scanner.py` — Tầm Soát Cổ Phiếu Kháng Thị Trường & Dẫn Sóng (Dynamic Resilient Leaders)
| Tên Class / Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Cốt Lõi |
| :--- | :--- | :--- | :--- |
| `ResilientMarketScanner.detect_recent_market_swings(...)` | `index_df, window=40, as_of_date=None` | `Dict[str, Any]` | Tự động nhận diện đỉnh Swing High gần nhất (ví dụ mốc 2026-10-23 quanh 1,774 điểm), đáy sâu nhất Swing Low (mốc 2026-11-03 quanh 1,699 điểm), trích xuất danh sách các phiên VNI giảm đỏ (`pct_change < 0`), % biến động ròng và mức rút lui tối đa (Max Drawdown). |
| `ResilientMarketScanner.detect_higher_low_divergence(...)` | `stock_df, benchmark_df, lookback=20` | `Tuple[bool, bool, bool]` | Định lượng phân kỳ tạo đáy sớm (Higher Low Divergence) giữa Cổ phiếu và VN-Index: So sánh đáy gần nhất ($Low_t$) và đáy swing trước ($Low_{t-k}$). Cổ phiếu giữ/nâng đáy ($Low_t \ge 0.99 \times Low_{t-k}$) trong khi VN-Index thủng đáy ($Low_{vni, t} < 0.995 \times Low_{vni, t-k}$). Trả về `(is_hl_divergence, is_stock_higher_low, is_vni_lower_low)`. |
| `ResilientMarketScanner.check_higher_low(...)` | `df, lookback=40` | `bool` | Kiểm tra cấu trúc 2 đáy gần nhất của cổ phiếu có nâng đáy không (`Swing Low 2 > Swing Low 1`), xác nhận tín hiệu tạo nền tích lũy trước thị trường chung. |
| `ResilientMarketScanner.check_vol_dryup_on_pullback(...)` | `stock_df, down_dates` | `bool` | Kiểm tra thanh khoản ở các phiên VN-Index giảm có cạn kiệt (`vol_ratio < 0.85x MA20` hoặc hệ số góc khối lượng `slope < 0`). |
| `ResilientMarketScanner.scan_resilient_stocks(...)` | `data_dir, benchmark_symbol, mode, custom_start_date, as_of_date, min_resilience_ratio, min_avg_volume=150_000, exchange_filter="Tất cả", progress_callback` | `pd.DataFrame` | Quét toàn bộ cổ phiếu trên thị trường, lọc sàn (HOSE, HNX, UPCOM), loại trừ mã tắt thanh khoản ($< 80\%$ phiên có lệnh), tính toán tỷ lệ giữ nhịp (`resilience_ratio`), số phiên xanh khi VNI đỏ, % biến động nhịp, Alpha, `GTGD TB 20P (Tỷ)`, Phân kỳ Higher Low Divergence (`🌟 Đáy 2 Sớm`, `is_higher_low`), Mansfield RS và VSA. Phân loại chuẩn: `🔥 Siêu Dẫn Sóng (Leader)` (kèm điều kiện thanh khoản thực tế $\ge 150k$ CP & $\ge 2.0$ tỷ VNĐ), `🌟 TẠO ĐÁY 2 SỚM (HIGHER LOW)`, `💪 Khỏe Hơn Thị Trường`, `⚠️ Yếu / Bán Bù (Eliminated)`. |
| `add_to_resilient_watchlist(...)` | `symbol, anchor_date, entry_ref_price=None, mode=None, notes="", data_dir=DATA_DIR, latest_market_date=None` | `Dict[str, Any]` | Lưu mã vào Radar với mốc neo $T+0$ (`anchor_date`). Lọc chính xác ngày trong dữ liệu cổ phiếu để lấy giá đóng cửa (`anchor_price`), MA20 neo (`anchor_ma20`), đáy hỗ trợ (`swing_low_support`) và tự động gán `mode = "REPLAY"` nếu chọn ngày quá khứ hoặc `mode = "LIVE"` nếu ở thời gian thực. |
| `sanitize_radar_records_mode(...)` | `data_dir=DATA_DIR, latest_market_date=None` | `int` | Rà soát toàn bộ các bản ghi trong `data/resilient_watchlist.json`, tự động chuẩn hóa các mã bị lưu sai `mode="LIVE"` sang `mode="REPLAY"` nếu `anchor_date < latest_market_date`. |
| `recalibrate_radar_anchor_prices(...)` | `data_dir=DATA_DIR` | `int` | Tự động quét lại toàn bộ bản ghi `mode="REPLAY"` trong `data/resilient_watchlist.json`, đọc lại file dữ liệu tìm đúng giá đóng cửa tại `anchor_date` để ghi đè `anchor_price` chuẩn xác và tính lại % Lãi/Lỗ (`pnl_pct`). |
| `audit_radar_records(...)` | `data_dir=DATA_DIR, current_view_date=None` | `List[Dict[str, Any]]` | Thuật toán kiểm chứng chuỗi đường đi giá từ $T+0$ đến $T+X$: Đánh giá 3 kịch bản: `🚀 BỨT PHÁ DẪN SÓNG (T+{X})` (tăng $\ge +5\%$ hoặc nổ nến SOS), `❌ BÁN BÙ / LOẠI BỎ (T+{X})` (thủng đáy hỗ trợ hoặc gãy MA20 vol $\ge 1.2x$), `⏳ ĐANG THỬ LỬA (T+{X})` (giữ nền giá an toàn). Tự động gọi `sanitize_radar_records_mode` và `recalibrate_radar_anchor_prices` trước khi audit. |
| `clean_violated_radar_records(...)` | `data_dir=DATA_DIR, current_view_date=None` | `int` | Tự động quét và dọn dẹp sạch toàn bộ các mã đã bị áp lực bán bù gãy nền khỏi Radar, trả về số lượng mã đã thanh lọc. |
| `remove_from_resilient_watchlist(...)` | `symbol, anchor_date=None` | `bool` | Xóa mã cổ phiếu khỏi Radar theo dõi động (hỗ trợ xóa theo cả mốc ngày neo cụ thể). |
| `update_and_audit_resilient_watchlist(...)` | `data_dir, as_of_date` | `List[Dict[str, Any]]` | Hàm wrapper tương thích ngược gọi trực tiếp `audit_radar_records`. |

---

### 2.20. `src/notifier.py` & `run_daily_scan.py` — Hệ Thống Thông Báo Tự Động Đa Kênh (Telegram & Email)
| Tên Class / Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Cốt Lõi |
| :--- | :--- | :--- | :--- |
| `AlertNotifier.send_telegram_alert(...)` | `message_text: str`, `parse_mode="Markdown"` | `bool` | Gửi tin nhắn định dạng Markdown qua Telegram Bot API (`requests.post`), tự động fallback plain text nếu lỗi parse và chỉ ghi `logger.warning` khi thiếu `.env` hoặc lỗi mạng. |
| `AlertNotifier.send_intraday_risk_alert(...)` | `symbol: str`, `alert_text: Optional[str]`, `session_date=None` | `bool` | Gửi cảnh báo Bẫy Kéo Giá / Râu Trên qua Telegram Bot kèm cơ chế chống spam **Debounce** (`_INTRADAY_ALERT_SENT_CACHE`), tối đa 1 lần/mã/phiên giao dịch. |
| `AlertNotifier.send_email_report(...)` | `subject`, `html_body`, `attachment_path=None`, `attachment_bytes=None` | `bool` | Gửi email tổng kết HTML qua SMTP Gmail (STARTTLS port 587) đính kèm file báo cáo Word/PDF (`.docx`/`.pdf`). |
| `AlertNotifier.format_next_session_triggers(...)` | `symbol`, `triggers_dict`, `price_now`, `pct_change` | `str` | Định dạng chuẩn tin nhắn `[VSA QUANT TRIGGER]` cho 3 nhánh kịch bản phiên kế tiếp kèm timestamp và nhắc kỷ luật phòng thủ. |
| `run_daily_scan(...)` (`run_daily_scan.py`) | `symbols=None`, `export_docx=True`, `send_telegram=True`, `send_email=True` | `None` | Quy trình quét hàng ngày cho `VNINDEX` và Watchlist (`PVD`, `CTS`, `TCH`...): tính `Next-Session Triggers` bắn Telegram, chạy 4 Agent xuất `reports/Bao_Cao_Wyckoff_*.docx` và gửi Email tự động. |
| `run_autopilot_mode(...)` (`run_daily_scan.py`) | `as_of_date=None`, `send_telegram=True`, `send_email=True` | `None` | Chế độ `--autopilot` cho Windows Task Scheduler sau 15h15: chạy `run_daily_autopilot` (`top_n=10`) và gửi tóm tắt Phần A & Phần B qua Telegram + Email đính kèm `Ke_Hoach_Hanh_Dong_*.md`. |

---

### 2.21. `src/batch_exporter.py` — Chạy Tự Động Phân Tích Đa Tầng Hàng Loạt (Batch Multi-Agent & Fact Sheet Exporter)
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Cốt Lõi |
| :--- | :--- | :--- | :--- |
| `parse_symbol_list(raw_text)` | `raw_text: str` | `List[str]` | Chuẩn hóa chuỗi danh sách mã cổ phiếu (phân tách bằng dấu phẩy/khoảng trắng/xuống dòng, viết hoa, loại trùng). |
| `run_batch_multi_agent_export(...)` | `symbols`, `data_dir`, `benchmark_symbol`, `as_of_date=None`, `lookback_bars=20`, `candle_bars=30`, `export_root="exports"`, `progress_callback=None` | `Dict[str, Any]` | Chạy tuần tự pipeline (`load_stock_data` $\rightarrow$ `analyze_vsa` $\rightarrow$ `calculate_mansfield_rs` $\rightarrow$ `analyze_orderflow` $\rightarrow$ `detect_vcp_multi_stage`) và Hội đồng 4 Agent (`lookback=20`) đồng bộ theo `as_of_date`. Cô lập lỗi từng mã (`try...except`), xuất cặp file đối soát `Bao_Cao_Wyckoff_{SYMBOL}_{DATE}.md` + `{DATE}_export_{SYMBOL}.csv` (30 phiên, 18 cột `utf-8-sig`) vào `exports/batch_{DATE}/` và đóng gói `Batch_Audit_{DATE}.zip`. |

---

### 2.22. `src/daily_autopilot.py` — Hệ Thống Tự Động Hóa Khép Kín Cuối Ngày (Daily End-of-Day Auto-Pilot)
| Tên Hàm | Tham Số Đầu Vào Chính | Đầu Ra | Nghiệp Vụ Cốt Lõi |
| :--- | :--- | :--- | :--- |
| `auto_select_top_candidates(...)` | `data_dir`, `benchmark_symbol`, `as_of_date=None`, `top_n=10`, `progress_callback=None` | `pd.DataFrame` | **Bộ Lọc Phễu Tự Động 3 Tầng:** (1) Ngành `Leading`/`Improving`, `Vol MA20 >= 150,000 CP`, `GTGD TB 20P >= 3.0 tỷ`; (2) `Mansfield RS > 0` VÀ (`Higher Low` hoặc `Close > MA50`); (3) Tín hiệu VSA tích cực trong 3P + **Veto Rule** loại bỏ mã xả `<= -2.5%`, `Close Pos <= 25%`, `Vol > 1.0x` trong 5P. Xếp hạng Confluence Score giảm dần lấy Top `top_n` (mặc định `10`). |
| `sync_to_google_drive(...)` | `batch_res`, `action_plan_path`, `drive_root=None` | `Dict[str, Any]` | Đồng bộ `.md`/`.csv` vào `Du_Lieu_Chung_Khoan_Hang_Ngay/{MÃ_CP}/` và `Ke_Hoach_Hanh_Dong_*.md` vào thư mục gốc trên Google Drive (Graceful Fallback nếu chưa gắn Drive). |
| `generate_action_plan_markdown(...)` | `date_tag`, `regime_info`, `vni_triggers`, `portfolio_rows`, `top_candidates_df` | `str` | Biên soạn **Tờ Trình Kế Hoạch Hành Động Ngày Mai** gồm 3 phần: Phần A (Bối cảnh VN-Index & tỷ trọng NAV tối đa), Phần B (Mệnh lệnh cho danh mục `OPEN`), Phần C (Top cơ hội giải ngân mới & ngưỡng Vol sáng `< 11h30`). |
| `run_daily_autopilot(...)` | `data_dir`, `benchmark_symbol`, `as_of_date=None`, `top_n=10`, `export_root="exports"`, `drive_root=None`, `progress_callback=None` | `Dict[str, Any]` | Điều phối toàn bộ quy trình khép kín: Phễu 3 Tầng $\rightarrow$ Hợp nhất `VNINDEX` + Vị thế `OPEN` + Watchlist + Top `top_n` $\rightarrow$ Batch Multi-Agent $\rightarrow$ Xuất `Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md` $\rightarrow$ Đồng bộ Google Drive. |

---

## 3. Cấu Trúc Các Cột Dữ Liệu Thực Tế Đang Xử Lý

### 3.1. Cấu Trúc Bản Ghi Nhị Phân Gốc Của FireAnt MetaKit (`AmiBroker/EOD/*.dat`)
Mỗi file `.dat` có kích thước bản ghi cố định **32 bytes** (`numpy.dtype('<2I6f')`), trong đó Bản ghi `0` là Header:
- **File Giá & Khối lượng (`stock/{SYM}.dat`, `index/{SYM}.dat`):**
  - `date` (`uint32` định dạng `YYYYMMDD`), `time` (`uint32`), `open`, `high`, `low`, `close`, `volume`, `open_int` (`float32`).
- **File Khối ngoại (`foreign/{SYM}_NN.dat`):**
  - Quy ước nến xanh của MetaKit khi Mua > Bán (`Close > Open`):
  - `close` = Khối lượng NN Mua (`foreign_buy`)
  - `open` = Khối lượng NN Bán (`foreign_sell`)
  - `open_int` = Giá trị NN Mua (`foreign_buy_val`, đơn vị VNĐ)
  - `volume` = Giá trị NN Bán (`foreign_sell_val`, đơn vị VNĐ)
- **File Cung Cầu (`supplydemand/{SYM}_CC.dat`):**
  - `close` = Tổng khối lượng Đặt Mua (`bid_vol`)
  - `open` = Tổng khối lượng Đặt Bán (`ask_vol`)

### 3.2. Cấu Trúc Cột Của DataFrame Sau Khi Chuẩn Hóa & Phân Tích Đầy Đủ
Sau khi đi qua pipeline (`load_stock_data` $\rightarrow$ `analyze_vsa` $\rightarrow$ `calculate_mansfield_rs` $\rightarrow$ `analyze_orderflow`), DataFrame của mỗi cổ phiếu gồm **45 cột chuẩn**:

| Nhóm Dữ Liệu | Tên Cột Trong DataFrame | Kiểu Dữ Liệu | Ý Nghĩa Thực Tế |
| :--- | :--- | :---: | :--- |
| **1. Cơ bản (OHLCV)** | `date` | `datetime64[ns]` | Ngày giao dịch (đã sắp xếp tăng dần). |
| | `open`, `high`, `low`, `close` | `float64` | Giá Mở cửa, Cao nhất, Thấp nhất, Đóng cửa (nghìn VNĐ). |
| | `volume` | `float64` | Khối lượng giao dịch khớp lệnh (Cổ phiếu). |
| **2. Khối Ngoại & Cung Cầu Gốc** | `foreign_buy`, `foreign_sell` | `float64` | Khối lượng Nước ngoài Mua và Bán (CP). |
| | `foreign_buy_val`, `foreign_sell_val` | `float64` | Giá trị Nước ngoài Mua và Bán (VNĐ). |
| | `foreign_net`, `foreign_net_cum`, `foreign_net_val` | `float64` | KL NN Mua ròng phiên, Lũy kế KL NN, và Giá trị NN Mua ròng phiên (VNĐ). |
| | `bid_vol`, `ask_vol` | `float64` | Tổng khối lượng Đặt Mua (Cầu) và Đặt Bán (Cung) trong phiên (CP). |
| **3. Chỉ Số VSA Wyckoff** | `spread`, `spread_ma`, `spread_ratio` | `float64` | Biên độ nến (`high - low`), TB 20 phiên của Spread, và Tỷ lệ Spread (`spread / spread_ma`). |
| | `close_pos`, `rolling_high_60` | `float64` | Vị trí đóng cửa trong nến (`0.0` = đóng tại đáy, `1.0` = đóng tại đỉnh) và Đỉnh cao nhất 60 phiên (`rolling_high_60`). |
| | `vol_ma20`, `vol_ma50`, `vol_ratio`, `vol_slope_5` | `float64` | TB Khối lượng 20 phiên, 50 phiên, Tỷ lệ đột biến khối lượng (`volume / vol_ma20`) và Hệ số góc hồi quy tuyến tính khối lượng 5 phiên (`vol_slope_5`). |
| | `vsa_signal`, `vsa_short`, `vsa_color`, `vsa_type` | `object` (`str`) | Nhãn 12 tín hiệu VSA (`LPS`, `SOS`, `SPRING`, `TEST-SP`, `BC`, `TEST`, `NS`, `ND`, `SV`, `UT`, `EVR-D`, `EVR-A`), mã viết tắt, mã màu Hex và hướng mũi tên. |
| **4. Sức Mạnh Tương Đối (RS)** | `index_close`, `rp` | `float64` | Giá đóng cửa của `VNINDEX` cùng ngày và Tỷ số giá tương đối ($RP$). |
| | `rp_ma`, `mansfield_rs`, `rs_status` | `float64` / `str` | Đường trung bình cơ sở của $RP$, giá trị **Mansfield RS** và xếp hạng sức mạnh. |
| **5. Orderflow & CVD** | `bid_ask_imbalance`, `bid_ask_ratio` | `float64` | Chênh lệch Đặt Mua – Đặt Bán (`bid_vol - ask_vol`) và Tỷ lệ Cầu/Cung (`bid_vol / ask_vol`). |
| | `volume_delta`, `cvd` | `float64` | Khối lượng chủ động ròng trong phiên và Đường lũy kế **CVD (Cumulative Volume Delta)**. |
| | `cvd_bullish_div`, `cvd_bearish_div`, `cvd_divergence` | `bool` / `str` | Cờ và nhãn cảnh báo Phân kỳ Dương (Hấp thụ ngầm) hoặc Phân kỳ Âm (Phân phối ngầm) giữa Giá và CVD. |
| **6. Vị Thế Đỉnh & Breakout** | `high_20`, `high_60`, `high_250` | `float64` | Đỉnh giá cao nhất 20 phiên (Tháng), 60 phiên (Quý) và 250 phiên (Đỉnh 52 tuần / All-Time High). |
| | `dist_high_20_pct`, `dist_high_60_pct`, `dist_high_52w_pct` | `float64` | Khoảng cách % từ giá đóng cửa hiện tại so với Đỉnh 20P, 60P và Đỉnh 52 tuần. |
| | `is_breakout_20`, `is_breakout_60`, `is_breakout_52w` | `bool` | Cờ logic bứt phá vượt Đỉnh Tháng, Đỉnh Quý và Đỉnh 52 Tuần (Vùng Bầu Trời Xanh - Blue Sky Expansion). |

---

## 4. Các Tính Năng Đã Chạy Tốt & Được Kiểm Chứng Thực Tế

1. **Kết nối & Giải mã trực tiếp 1,546 mã từ kho dữ liệu `D:\Du lieu FireAnt`:**
   - Tự động nhận diện đồng thời file nhị phân `.dat` trong `AmiBroker/EOD` và file `.csv`/`.xlsx`.
   - Đã chuẩn hóa chính xác chiều dữ liệu Khối ngoại (`_NN.dat`) và Cung cầu (`_CC.dat`) theo quy ước nến AmiBroker của FireAnt MetaKit (đối chiếu khớp chính xác các mã mua ròng/bán ròng mạnh như `MBB`, `HPG`, `VCB`, `STB`).
   - Tối ưu hóa đọc nhảy byte cuối file (`tail_records`) và bộ nhớ đệm (`_SYMBOLS_CACHE`, `_BENCHMARK_CACHE`), rút ngắn thời gian quét toàn thị trường 1,546 mã xuống chỉ còn **12 – 16 giây**.

2. **Phân tích Đa Khung Thời Gian (Tab 1: Khung Ngày `D1` & Tab 2: Khung Tuần `W1`):**
   - Biểu đồ tương tác 4 tầng Plotly hoạt động mượt mà với đầy đủ chú thích mũi tên VSA (`LPS`, `SOS`, `TC`, `NS`, `SV`, `UT`, `EVR`), đường viền thu hẹp biên độ VCP, đường ngang Pivot màu vàng và hộp chú giải học thuật Wyckoff.

3. **Bộ Lọc Quét Thị Trường VSA + VCP + Mansfield RS (Tab 3):**
   - Tầm soát chính xác các cổ phiếu có tín hiệu mua VSA trong 1–3 phiên gần nhất, có `Mansfield RS > 0` và cấu trúc `VCP`.
   - Hỗ trợ sắp xếp theo **Tín hiệu VSA (ưu tiên `LPS (Sau SOS)` $\rightarrow$ `SOS / Breakout` $\rightarrow$ `Test Cung` $\rightarrow$ `No Supply`) và Khối lượng giảm dần**.

4. **Bộ Lọc Cổ Phiếu Nước Ngoài Mua Ròng Trong Tuần & Cầu Chủ Động (Tab 4):**
   - Tổng hợp chính xác giá trị/khối lượng Khối ngoại mua ròng và Cầu chủ động ròng trong tuần (5 phiên, tuần lịch hiện tại hoặc 10 phiên), sắp xếp từ trên xuống dưới kèm phân kỳ CVD và tín hiệu VSA.

5. **Bộ Lọc Cổ Phiếu Tạo Đáy Trước VN-Index — Early Reversal Leaders (Tab 5):**
   - Tự động xác định đáy `VN-Index` trong khung quan sát (`15 – 60 phiên`), tìm đáy cục bộ (Local Trough) của từng cổ phiếu, kiểm tra điều kiện giữ vững đáy (`holds_bottom`), tô màu nổi bật các **Siêu cổ phiếu tạo đáy trước `>= 3 phiên`** và cho phép click chọn trực tiếp từng dòng để xem ngay biểu đồ đa tầng.

6. **Module Backtesting & Thống Kê Xác Suất Định Lượng (Tab 6):**
   - Kiểm thử lịch sử các điểm mua `LPS (Sau SOS)` và `VCP Breakout` (kèm điều kiện `Mansfield RS > 0`) trên từng cổ phiếu hoặc danh mục thị trường (100 – 250 mã thanh khoản cao).
   - Hiển thị 3 thẻ Metric chuyên sâu cho `T+5`, `T+10`, `T+20` (`Win Rate %`, `Realized R:R`, xác suất chạm `TP1 +7%`, `TP2 +15%`, dính `SL -5%`, `Expectancy %`, `Profit Factor`) kèm bảng chi tiết từng giao dịch lịch sử.

7. **Công Cụ Tính Toán Quy Mô Lệnh & Quản Trị Rủi Ro VSA (`src/risk_manager.py` & Tab 1):**
   - Tự động dò đáy nến `LPS (Sau SOS)` / `Test Cung` / `Swing Low 5 phiên` để gợi ý mức giá cắt lỗ kỹ thuật hợp lý (khống chế tối đa `-8.0%`).
   - Tính toán chính xác khối lượng cổ phiếu mua theo lô chẵn `100 CP` dựa trên `% Rủi ro / NAV` (mặc định `1.5%`) và trần phân bổ danh mục (`25% NAV`), hiển thị 4 thẻ Metric trực quan cùng **Bảng kế hoạch giải ngân & chốt lời 4 bước** (`TP1 = 1:2`, `TP2 = 1:3`).

8. **Bộ Lọc Cổ Phiếu Đóng Cửa Trên Đường MA100 & MA200 (Tab 7):**
   - Quét toàn thị trường để tìm các cổ phiếu giữ vững xu hướng tăng trung – dài hạn (`Close > MA100` & `Close > MA200`), hoặc đạt chuẩn `Giá > MA50 > MA100 > MA200`, hoặc vừa bứt phá lên trên `MA100/MA200`.
   - Hiển thị trực tiếp đầy đủ giá tại **4 đường trung bình động `MA20`, `MA50`, `MA100`, `MA200`** kèm `% Trên MA100`, `% Trên MA200`, tín hiệu VSA (1–3P) và Mansfield RS.

9. **Bộ Lọc Ngày Khai Thác Trong Quá Khứ (`📅 Ngày khai thác (Quá khứ)`) Đồng Bộ Trên Cả 11 Tab:**
   - Cho phép người dùng chọn bất kỳ ngày giao dịch nào trong quá khứ ngay tại Sidebar hoặc từng Tab (Tab 1 $\rightarrow$ Tab 11) để tái lập chính xác biểu đồ đa tầng và kết quả quét cổ phiếu tại đúng ngày đó (phục vụ kiểm nghiệm lại điểm mua/bán lịch sử).

10. **Tối Ưu Hóa Chuyên Sâu 03 Logic Định Lượng VSA Wyckoff (`ND`, `EVR-D / EVR-A`, `Volume Slope`):**
    - **Nhận diện nến `No Demand (ND)` theo chuẩn Tom Williams:** Tách biệt hoàn toàn nến tăng thân hẹp thiếu cầu (`ND` - cảnh báo vàng cam `#f59e0b`) khỏi nến giảm cạn cung (`NS` - tích lũy xanh).
    - **Phân loại Bối cảnh Vị trí (Location Context) cho phiên `Effort vs Result (EVR)`:** Tự động phân tách thành **`EVR-D` (Phân phối ngầm tại đỉnh 60 phiên / cách xa MA50 > 15% — màu đỏ `#dc2626`)** và **`EVR-A` (Hấp thụ cung tại nền / gần MA20-MA50 — màu xanh lam `#0284c7`)**.
    - **Ràng buộc Độ dốc Khối lượng (`Volume Slope < 0`) trong nhịp Pullback tạo `LPS` & `VCP`:** Sử dụng hệ số góc hồi quy tuyến tính chuẩn hóa (`_calc_volume_linear_slope` và `vol_slope_5`) để đảm bảo thanh khoản thực sự dốc xuống (cạn cung dần) trong các nhịp rũ `LPS (Sau SOS)` và các vòng thu hẹp biên độ `VCP`.

11. **Thẻ Khuyến Nghị & Phiếu Lệnh Kỹ Thuật Tổng Hợp (`src/signal_generator.py` & Tab 1):**
    - Chấm điểm **Confluence Score (0 - 100 điểm)** tổng hợp 5 tiêu chuẩn khắt khe (Cấu trúc MA Trend, Tín hiệu VSA & Độ dốc Vol Slope, Mansfield RS vs VN-Index, Mẫu hình co hẹp VCP, Dòng tiền CVD & Khối ngoại).
    - Đưa ra khuyến nghị hành động dứt khoát: **`MUA MẠNH`** (xanh ngọc), **`MUA THĂM DÒ`** (xanh dương), **`THEO DÕI`** (xám), **`CẢNH BÁO HẠ TỶ TRỌNG`** (vàng cam), hoặc **`BÁN`** (đỏ).
    - Tính toán sẵn **3 mức giá hành động** (Giá vào lệnh Entry, Giá cắt lỗ Stop Loss theo đáy LPS/Kỹ thuật, Mục tiêu chốt lời TP1 tỷ lệ Risk/Reward 1:2) và Checklist 5 tiêu chuẩn kèm nhận định tóm tắt ngắn gọn.

12. **Bộ Chuyển Mã Nhanh & Watchlist Bền Vững (`src/watchlist_manager.py` & Sidebar):**
    - Lưu danh mục theo dõi yêu thích vào `data/watchlist.json`.
    - Hiển thị danh sách nút bấm nhanh (Button Chips) ngay tại Sidebar giúp chuyển đổi biểu đồ tức thì chỉ với 1 cú click.
    - Nút bấm `⭐ Thêm vào Watchlist` / `❌ Bỏ khỏi Watchlist` ngay tại đầu Tab 1.

13. **Báo Cáo Sức Khỏe Thị Trường — Traffic Light Regime (`src/market_regime.py`):**
    - Banner Đèn Giao Thông hiển thị nổi bật trên cùng WebApp: **🟢 ĐÈN XANH** (Uptrend), **🟡 ĐÈN VÀNG** (Phân hóa), **🔴 ĐÈN ĐỎ** (Phân phối/Rủi ro cao).
    - Tự động đếm **Số Ngày Phân Phối (25 phiên)** theo William O'Neil và đo **Độ Rộng Thị Trường (% Cổ phiếu > MA20 & MA50)**.
    - Kết nối cảnh báo trực tiếp vào Thẻ Khuyến Nghị Tab 1 để hạ mức giải ngân khi thị trường chung gặp rủi ro lớn.

14. **Quản Lý Vị Thế Thực Tế & Nhật Ký Giao Dịch (`src/portfolio_tracker.py` & Tab 8):**
    - Nút bấm **`📝 Lưu vị thế này vào Sổ Giao Dịch`** tại công cụ Quản trị rủi ro Tab 1 giúp ghi nhận lệnh tức thì vào `data/portfolio_positions.csv`.
    - **Tab 8 (Sổ Lệnh & Vị Thế Thực Tế):** Thống kê tổng vốn, giá trị thị trường, PnL (VNĐ và %), tự động quét giá FireAnt mới nhất để kích hoạt cảnh báo **🎯 Chạm TP1 (Bán 50%)**, **🚀 Chạm TP2 (Chốt toàn bộ)**, hoặc **🚨 Chạm Stop Loss (Cắt lỗ khẩn cấp)**.
    - Hỗ trợ nút đóng vị thế và lưu trữ kho lưu trữ các lệnh đã đóng trong quá khứ.

15. **Bóc Tách Cấu Trúc Nến Hằng Ngày & Soi Hành Động Giá (Bar-by-Bar Reader - Tab 10):**
    - Bóc tách cấu trúc vi mô của từng cây nến: OHLC, thân nến, râu trên, râu dưới, vị trí đóng cửa Close Position (0% - 100%), độ giãn biên độ Spread vs MA20, khối lượng vs MA20.
    - Cây quyết định (Decision Tree) 6 cấp ưu tiên phân định rạch ròi, loại bỏ hoàn toàn mâu thuẫn nhãn VSA và hiện tượng lặp từ ngữ.

16. **Mô Hình Hybrid: Lõi Định Lượng Quy Tắc Nhanh + AI Diễn Giải Chuyên Sâu Gemini (`src/ai_narrator.py` - Tab 1 & Tab 10):**
    - **Nén định lượng đa phiên:** Trích xuất nhanh thông số 1 Tuần (5 phiên) hoặc 1 Tháng (20 phiên) bao gồm giá mở, giá hiện tại, % tăng/giảm ròng, biên độ co giãn Max/Min, tỷ lệ phiên tăng/giảm, dòng tiền Nước ngoài mua ròng, Mansfield RS và danh sách các tín hiệu VSA xuất hiện trong chu kỳ.
    - **AI Giám đốc Giao dịch Wyckoff / VSA (Gemini):** Đóng vai trò Giám đốc Giao dịch Định lượng xuất bản báo cáo 3 phần sắc sảo: **Phần 1: Bản chất hành vi Smart Money**, **Phần 2: Kiểm định cung cầu giai đoạn cuối**, **Phần 3: Kế hoạch tác chiến & Vùng giá mua an toàn (Buy Zone, Stop Loss, Target, R:R)**.
    - **Tự động Fallback thông minh:** Luôn đảm bảo kết quả chính xác 100% qua Lõi Quy Tắc Định Lượng Wyckoff ngay cả khi không có kết nối Internet hoặc chưa cài đặt `GEMINI_API_KEY`.
    - **Tích hợp đồng bộ:** Hiển thị widget tương tác trên cả **Tab 10 ("Soi Nến Hằng Ngày")** và **Tab 1 ("Phân Tích Đa Tầng")**.

17. **Phân Hệ Đa Tác Nhân Plug-and-Play (`src/agents/` - Multi-Agent System):**
    - **Agent 1 (QuantDiagnostician):** Trích xuất Fact Sheet 100% số học thuần túy, lọc chính xác các phiên Shock Vol (`>= 1.5x`), Dry-up Vol (`<= 0.75x`), tín hiệu VSA, MA20/50/200, Mansfield RS và Khối ngoại.
    - **Agent 2 & 3 (WyckoffStrategist):** Động cơ nhận thức kép đối kháng: Góc nhìn Thuận (bóc tách Smart Money, gom hàng/đẩy giá) và Góc nhìn Phản biện rủi ro (Devil's Advocate, truy tìm râu nến xả, cản đỉnh cũ, và chỉ định mốc vi phạm kịch bản).
    - **Agent 4 (ExecutiveReporter):** Chốt 1 trong 4 khuyến nghị dứt khoát, khóa 4 tham số giao dịch (Vùng mua, Cắt lỗ %, TP1/TP2, R:R dạng `X.X : 1`) và hỗ trợ xuất bản báo cáo ra file Markdown (`.md`) và Word (`.docx`).

18. **Bộ Não Tri Thức Kế Thừa & Playbook Tự Động Hóa (`src/knowledge_base/`):**
    - **Tự động ghi nhận (Auto-Logging):** Khi người dùng bấm chạy phân tích đa tác nhân, hệ thống tự động ghi nhận thông số vào hàng đợi `data/pending_evaluations.json`.
    - **Tự động kiểm chứng (Auto-Auditing):** Mỗi khi khởi động ứng dụng, hệ thống quét lại giá thực tế sau `T+10..T+20` phiên. Chạm TP1/TP2 tự động đóng gói thành Ca Mẫu Thành Công (`SUCCESSFUL_EXPANSION`), dính Stop Loss tự động phân tích lý do vi phạm đưa vào Ca Mẫu Bẫy Giá Thất Bại (`FAILED_BREAKOUT_TRAP`).
    - **Tự động đào thải (FIFO):** Duy trì tối đa 5 ca Thành công và 3 ca Bẫy giá để chống phình to token Prompt.
    - **Widget Trạng Thái Bộ Não Playbook (Tab 10):** Báo cáo số ca kiểm chứng và cho phép mở rộng xem chi tiết bài học kinh nghiệm.

19. **Tầm Soát Cổ Phiếu Kháng Thị Trường & Dẫn Sóng (Dynamic Resilient Leaders - Tab 11):**
    - **Nhận diện chu kỳ linh động:** Tự động bắt đỉnh Swing High & đáy Swing Low sâu nhất của VN-Index (mặc định mốc đỉnh gần nhất quanh 1,774 điểm, đáy 1,699 điểm) hoặc cho phép nhà đầu tư chủ động chọn mốc đỉnh bắt đầu nhịp chỉnh.
    - **Lượng hóa mức độ giữ nhịp:** Tính toán chính xác số phiên cổ phiếu giữ giá hoặc xanh ngược dòng trên tổng số phiên VNI giảm đỏ (`resilience_ratio`), % biến động nhịp, tỷ suất sinh lời vượt trội (Alpha), cấu trúc 2 đáy nâng dần (`Swing Low 2 > Swing Low 1`) và hiện tượng cạn kiệt thanh khoản khi điều chỉnh.
    - **Phân loại trạng thái dòng tiền:** Nhận diện các siêu cổ phiếu `🔥 Siêu Dẫn Sóng (Leader)` (giữ nhịp $\ge 75\%$, sinh lời dương, nâng đáy kèm tín hiệu nến Mua VSA), `💪 Khỏe Hơn Thị Trường` ($\ge 60\%$) và cảnh báo `⚠️ Yếu / Bán Bù (Eliminated)`.
    - **Radar theo dõi động T+5:** Lưu và tự động kiểm chứng áp lực bán bù sau 3–5 phiên để phân định cổ phiếu bứt phá dẫn sóng thật (`✅ Xác Nhận Dẫn Sóng`) hay bẫy tăng giá suy yếu (`❌ Bán Bù / Loại Bỏ`).
    - **Biểu đồ nến so kèo đa tầng:** Trực quan hóa tương quan biến động giữa cổ phiếu và VN-Index với các dải màu highlight các phiên VNI giảm điểm.

---

## 5. Hướng Dẫn Sử Dụng Chi Tiết Cho Người Dùng (User Guide)

### 5.1. Khởi Động Hệ Thống, Chọn Ngày Khai Thác & Kết Nối Dữ Liệu

1. **Yêu cầu môi trường:**
   Mở cửa sổ Terminal / PowerShell tại thư mục dự án `d:\Antigravyti\Kiemcom_chungkhoan` và cài đặt thư viện (nếu chạy lần đầu):
   ```powershell
   pip install -r requirements.txt
   ```
2. **Lệnh khởi chạy WebApp:**
   ```powershell
   streamlit run app.py
   ```
   Sau khi chạy lệnh, trình duyệt sẽ tự động mở giao diện tại `http://localhost:8501`.
3. **Cấu hình nguồn dữ liệu & Ngày khai thác ở thanh Sidebar bên trái:**
   - **Thư mục dữ liệu FireAnt:** Mặc định trỏ tới `D:\Du lieu FireAnt`. Hệ thống tự động quét cả kho nhị phân `AmiBroker\EOD` của FireAnt MetaKit lẫn các file `.csv` / `.xlsx`.
   - **📅 Ngày khai thác dữ liệu (Mặc định = Phiên mới nhất):**
     - Nếu để ở ngày mới nhất: Hệ thống phân tích và quét cổ phiếu theo dữ liệu hiện tại.
     - Nếu chọn một **ngày bất kỳ trong quá khứ** (hoặc chọn trực tiếp ở ô `📅 Ngày khai thác (Quá khứ)` đầu mỗi Tab): Toàn bộ biểu đồ, thẻ Metric, công cụ Quản trị Rủi ro và 4 bộ lọc Screener sẽ tự động cắt dữ liệu đúng tại ngày đó để bạn tua lại lịch sử (Replay) mà không bị nhìn trước tương lai (No Look-ahead Bias).
   - **Chế độ vận hành:** Chọn chế độ tương ứng để ưu tiên đưa Tab bạn muốn dùng lên vị trí đầu tiên:
     - `Phân tích chi tiết từng mã` (Mở sẵn **Tab 1**)
     - `Cổ Phiếu Đề Kháng & Dẫn Sóng (Resilient Leaders)` (Mở sẵn **Tab 11**)
     - `Bộ lọc Cổ Phiếu Trên MA100 & MA200` (Mở sẵn **Tab 7**)
     - `Backtest & Thống Kê Xác Suất` (Mở sẵn **Tab 6**)
     - `Bộ lọc Cổ Phiếu Tạo Đáy Trước VN-Index` (Mở sẵn **Tab 5**)
     - `Bộ lọc NN Mua Ròng & Cầu Chủ Động Tuần` (Mở sẵn **Tab 4**)
     - `Bộ lọc quét thị trường Screener` (Mở sẵn **Tab 3**)

---

### 5.2. Hướng Dẫn Sử Dụng Chi Tiết 11 Tab Nghiệp Vụ

#### 📊 Tab 1: Phân Tích Đa Tầng Chi Tiết Từng Mã (Khung Ngày D1)
- **Mục đích:** Soi toàn diện cấu trúc Giá – Khối lượng – Độ dốc Volume – Sức mạnh tương đối – Dòng tiền của 1 cổ phiếu cụ thể, nhận Khuyến nghị dứt khoát kèm 3 mức giá hành động và tính toán khối lượng đi tiền.
- **Thẻ Khuyến Nghị & Phiếu Lệnh Tổng Hợp (Hiển thị ngay đầu Tab 1):**
  1. **Khung Kết Luận Khuyến Nghị (Bên trái):**
     - **Action Badge:** Nhãn hành động trực quan tô màu nổi bật (`🚀 MUA MẠNH`, `🔵 MUA THĂM DÒ`, `⚪ THEO DÕI`, `⚠️ CẢNH BÁO HẠ TỶ TRỌNG`, `🔴 BÁN / ĐỨNG NGOÀI`).
     - **Thanh Progress Bar Điểm Hội Tụ (Confluence Score):** Chấm điểm từ `0` đến `100` điểm dựa trên thuật toán tổng hợp 5 tiêu chuẩn.
     - **Đoạn tóm tắt nhận định:** Lời giải thích ngắn gọn bằng tiếng Việt về lý do khuyến nghị và hành động cụ thể cần làm.
  2. **Phiếu Lệnh Kỹ Thuật 3 Mức Giá Hành Động (Bên phải trên):**
     - **📍 Giá Vào Lệnh (Entry):** Giá đóng cửa phiên hiện tại (hoặc ngày quá khứ được chọn).
     - **🛑 Giá Cắt Lỗ (Stop Loss):** Tự động dò đáy nến `LPS (Sau SOS)` gần nhất (hoặc Test Cung/SOS/đáy Swing) để đưa ra mức cắt lỗ kỹ thuật, khống chế tối đa không quá `-8.0%`.
     - **🎯 Mục Tiêu Chốt Lời (TP1):** Tự động tính toán theo tỷ lệ chuẩn Risk/Reward `1:2` (kỳ vọng lợi nhuận gấp đôi mức chịu rủi ro).
  3. **Checklist 5 Tiêu Chuẩn Định Lượng Khắt Khe (Bên phải dưới):**
     - `1. Xu Hướng Giá & Cấu Trúc MA` (Tối đa 25 điểm): Đánh giá vị thế giá so với MA20, MA50, MA100, MA200.
     - `2. Tín Hiệu VSA & Độ Dốc Khối Lượng` (Tối đa 25 điểm): Kiểm tra các điểm tựa LPS, Test Cung, SOS, EVR-A và trừ điểm mạnh nếu có Upthrust, EVR-D, No Demand.
     - `3. Sức Mạnh Mansfield RS vs VN-Index` (Tối đa 20 điểm): Xác nhận cổ phiếu đang dẫn dắt thị trường (RS > 0).
     - `4. Cấu Trúc Co Hẹp Biến Động VCP` (Tối đa 15 điểm): Đánh giá số vòng co hẹp và khoảng cách tới Pivot.
     - `5. Dòng Tiền CVD & Khối Ngoại 5P` (Tối đa 15 điểm): Phát hiện phân kỳ dương CVD và giá trị mua ròng của khối ngoại.
- **Cách đọc 4 Thẻ Metric bổ trợ:**
  1. **Thẻ Giá & VSA:** Cho biết giá đóng cửa, `% thay đổi`, `Spread Ratio`, `Close Pos` và nhãn VSA mới nhất (Tô màu **Xanh lá** nếu là tín hiệu Mua `LPS`, `SOS`, `TEST`, `NS`, `EVR-A`; tô màu **Cam/Đỏ** nếu là tín hiệu cảnh báo `ND`, `EVR-D`, `UT`).
  2. **Thẻ Cấu trúc VCP:** Cho biết cổ phiếu đã đạt chuẩn mẫu hình **VCP (Volatility Contraction Pattern)** hay đang thu hẹp biên độ, giá **Pivot** cần vượt và khoảng cách `%` tới Pivot.
  3. **Thẻ Sức mạnh Mansfield RS:** Nếu **`Mansfield RS > 0`** (màu xanh), cổ phiếu đang khỏe hơn `VN-Index` (dòng tiền dẫn dắt).
  4. **Thẻ Orderflow & Khối ngoại:** Hiển thị tỷ lệ `Đặt Mua / Đặt Bán`, trạng thái **Phân kỳ CVD** (Hấp thụ ngầm hay Phân phối ngầm) và lượng **Nước ngoài Mua/Bán ròng**.
- **Cách đọc Biểu đồ Đa tầng (4 Tầng đồng bộ trục thời gian):**
  - **Tầng 1 (Nến OHLC + 9 Nhãn VSA + VCP):**
    - Mũi tên **hướng lên dưới đáy nến**: Tín hiệu tích cực (`LPS`, `SOS`, `TEST`, `NS`, `SV`, `EVR-A`).
    - Mũi tên **hướng xuống trên đỉnh nến**: Tín hiệu cảnh báo (`UT` đỏ, `EVR-D` đỏ xả ngầm vùng đỉnh, `ND` vàng cam tăng thiếu cầu).
    - Đường đứt nét màu tím nối các đỉnh/đáy vòng co hẹp VCP và đường ngang màu vàng (**VCP Pivot**).
  - **Tầng 2 (Khối lượng & MA20 Volume):** Kiểm tra sự cạn kiệt thanh khoản ở nhịp chỉnh (`Vol Slope < 0`, các cột Volume thấp dần dưới đường `MA20`) và bùng nổ thanh khoản ở phiên `SOS`.
  - **Tầng 3 (Mansfield RS):** Tìm kiếm cổ phiếu có đường `Mansfield RS` nằm trên trục `0.0` và hướng lên.
  - **Tầng 4 (Khối ngoại & Đường CVD):** Cột xanh/đỏ là Khối ngoại mua/bán ròng; đường màu trắng kem là **Lũy kế Cầu chủ động (CVD)**.
- **Bảng Chi tiết VCP & Nhật ký Tín hiệu VSA (cuối Tab 1):**
  - Cung cấp thêm cột **`Độ Dốc Vol (Vol Slope)`** cho từng nhịp co hẹp VCP và cột **`Vol Slope 5P`** trong Nhật ký 25 tín hiệu VSA gần nhất (giá trị `< 0` xác nhận khối lượng đang giảm dần chuẩn quy tắc Wyckoff).

---

#### ⏱️ Tab 2: Đa Khung Thời Gian — Tuần (W1) vs Ngày (D1)
- **Mục đích:** Đối chiếu xu hướng lớn trên khung Tuần (`W1`) trước khi tìm điểm vào lệnh trên khung Ngày (`D1`).
- **Cách sử dụng:**
  - Chọn **📅 Ngày khai thác (Quá khứ)** nếu muốn kiểm tra đa khung tại một thời điểm lịch sử.
  - Nhìn biểu đồ **Khung Tuần (`W1`)** bên trái để xác nhận cổ phiếu nằm trên `MA20 tuần`, `Mansfield RS Tuần > 0` và không có nến `EVR-D` / `UT` tuần.
  - Nhìn sang biểu đồ **Khung Ngày (`D1`)** bên phải để canh điểm mua tại nền VCP hoặc điểm `LPS (Sau SOS)`.

---

#### 🔍 Tab 3: Bảng Quét Tín Hiệu VSA – VCP – Mansfield RS (Market Screener)
- **Mục đích:** Tầm soát toàn bộ 1,546 mã để tìm danh sách cổ phiếu hội tụ **Tín hiệu VSA + Mansfield RS + Cấu trúc VCP**.
- **Các bước thao tác:**
  1. Chọn **📅 Ngày khai thác (Quá khứ)** (mặc định là phiên mới nhất).
  2. Chọn **Loại tín hiệu VSA mục tiêu**:
     - Để **`Tất cả`** để quét toàn bộ nhóm tín hiệu Mua VSA (`LPS (Sau SOS)`, `SOS / Breakout`, `Test Cung`, `No Supply`, `EVR - Hấp thụ cung (Absorption)`).
     - Hoặc chọn riêng từng nhãn cụ thể, kể cả lọc riêng nhóm cảnh báo **`No Demand (Tăng thiếu cầu)`** hoặc **`EVR - Phân phối ngầm (Dumping)`** để kiểm tra các mã cần tránh/chốt lời.
  3. Chọn **Thứ tự sắp xếp**: Mặc định ưu tiên **`Tín Hiệu VSA & Khối Lượng Giảm Dần`**.
  4. Nhấn **`🚀 Chạy Quét Toàn Thị Trường`** và **Click vào bất kỳ dòng cổ phiếu nào** trong bảng để xem ngay Biểu đồ Đa tầng bên dưới.

---

#### 🌊 Tab 4: Bộ Lọc Cổ Phiếu Nước Ngoài Mua Ròng Trong Tuần & Cầu Chủ Động
- **Mục đích:** Phát hiện các cổ phiếu đang được **Khối ngoại gom ròng mạnh nhất trong tuần** đồng thời có **Lực cầu chủ động (`Đặt Mua > Đặt Bán`)** áp đảo.
- **Các bước thao tác:**
  1. Chọn **📅 Ngày khai thác (Quá khứ)** và **Chu kỳ tính tổng tuần** (`5 phiên gần nhất`, `Tuần lịch hiện tại` hoặc `10 phiên`).
  2. Chọn **Chế độ lọc**: `Cả hai: NN Mua Ròng > 0 & Cầu Chủ Động > 0`, hoặc lọc riêng từng tiêu chí.
  3. Click vào mã bất kỳ trong bảng để kiểm tra biểu đồ nến và dòng tiền ở phía dưới.

---

#### 🚀 Tab 5: Bộ Lọc Cổ Phiếu Tạo Đáy Trước VN-Index (Early Reversal Leaders)
- **Mục đích:** Tìm kiếm các cổ phiếu dừng rơi và tạo đáy đi lên trước khi `VN-Index` chạm đáy hoảng loạn.
- **Các bước thao tác:**
  1. Chọn **📅 Ngày khai thác (Quá khứ)** (ví dụ chọn thời điểm ngay sau khi VN-Index vừa tạo đáy nhịp chỉnh) và kéo thanh trượt **Khung quan sát dò đáy (`15 – 60` phiên)**.
  2. Nhấn **`🚀 Quét Bảng Xếp Hạng Dòng Tiền`**:
     - Các dòng **tô màu xanh ngọc đậm (`>= 3 phiên`)** là nhóm **🔥 Siêu Cổ Phiếu Dẫn Sóng**.
     - Kết hợp nhìn cột **`Tín Hiệu VSA (1-3P)`** để chọn mã vừa tạo đáy trước thị trường, vừa xuất hiện `LPS` / `Test Cung` / `EVR-A`.

---

#### 🎯 Tab 6: Backtest & Thống Kê Xác Suất Định Lượng (`T+5`, `T+10`, `T+20`)
- **Mục đích:** Kiểm chứng bằng số liệu xác suất lịch sử cho tín hiệu `LPS (Sau SOS)` và `VCP Breakout` (kèm `Mansfield RS > 0`) tính đến **📅 Ngày khai thác (Quá khứ)** được chọn.
- **Các bước thao tác:**
  1. Chọn **Phạm vi dữ liệu Backtest** (`Cổ phiếu đang chọn` hoặc `Danh mục Thị trường 100–250 mã thanh khoản cao`).
  2. Tùy chỉnh ngưỡng **Stop Loss (`-5%`)**, **Take Profit 1 (`+7%`)**, **Take Profit 2 (`+15%`)** và nhấn **`⚡ Chạy Backtest & Thống Kê Xác Suất`**.
  3. Đánh giá qua 3 thẻ Metric (`T+5`, `T+10`, `T+20`) và click vào từng lệnh trong bảng nhật ký bên dưới để xem lại biểu đồ tại thời điểm phát sinh lệnh.

---

#### 📈 Tab 7: Bộ Lọc Cổ Phiếu Đóng Cửa Trên Đường MA100 & MA200 (Kèm MA20 & MA50)
- **Mục đích:** Tầm soát các cổ phiếu đang giữ vững xu hướng tăng trung và dài hạn (**Stage 2 Uptrend** theo Mark Minervini), kết hợp tín hiệu điểm mua VSA ngắn hạn.
- **Các bước thao tác:**
  1. Chọn **📅 Ngày khai thác (Quá khứ)** (mặc định là phiên mới nhất).
  2. Chọn **Điều kiện xu hướng MA100 & MA200**:
     - `Giá đóng cửa > MA100 & > MA200 (Tất cả)`
     - `Uptrend chuẩn: Giá > MA50 > MA100 > MA200` *(Khuyên dùng để chọn cổ phiếu kênh trên mạnh nhất)*
     - `Vừa bứt phá vượt lên trên MA100/MA200 (1-5 phiên)` *(Bắt sớm cổ phiếu chuyển pha từ tích lũy sang tăng giá)*
  3. Chọn **Kết hợp Tín hiệu VSA (1-3P)**: Có thể để `Tất cả`, `Chỉ mã có Tín hiệu Mua VSA (1-3P)`, hoặc lọc riêng `LPS (Sau SOS)`, `SOS / Breakout`, `Test Cung`, `No Supply`, `EVR - Hấp thụ cung (Absorption)`.
  4. Nhấn **`🚀 Quét Cổ Phiếu Trên MA100 & MA200`**:
     - Bảng kết quả hiển thị đầy đủ giá tại **4 đường trung bình động: `MA20`, `MA50`, `MA100`, `MA200`** cùng `% Trên MA100`, `% Trên MA200` và `Mansfield RS`.
     - Click trực tiếp vào bất kỳ dòng cổ phiếu nào để mở ngay Biểu đồ Đa tầng của mã đó ở bên dưới.

---

#### 💼 Tab 8: Sổ Lệnh & Quản Lý Vị Thế Thực Tế (Portfolio Tracker & Paper Trading)
- **Mục đích:** Quản lý vòng đời lệnh giao dịch (Trade Lifecycle), kiểm soát danh mục theo kỷ luật Wyckoff / VSA, tự động cập nhật Lãi/Lỗ theo giá FireAnt mới nhất và phát tín hiệu cảnh báo Chốt Lời / Cắt Lỗ.
- **Các tính năng cốt lõi:**
  1. **Thẻ Tổng Quan Danh Mục:**
     - `Tổng vốn đầu tư gốc` (VNĐ).
     - `Tổng giá trị thị trường` (VNĐ).
     - `Tổng Lãi/Lỗ (PnL)` (Số tiền VNĐ và tỷ lệ %).
     - `Phân bổ vị thế:` Đếm số mã Lãi và số mã Lỗ, tỷ lệ Win Rate hiện tại của danh mục.
  2. **Bảng Danh Sách Vị Thế Đang Mở (OPEN POSITIONS):**
     - Hiển thị chi tiết từng vị thế: Mã CK, Ngày mua, Giá vốn, Khối lượng, Giá thị trường hiện tại, Stop Loss, TP1, TP2, Lãi/Lỗ và Cột Cảnh Báo Hành Động.
     - **Cơ chế Cảnh báo tự động:**
       + 🎯 **`CHẠM TP1 (Gợi ý chốt lời 50%)`**: Khi Giá thị trường $\ge$ Giá TP1 (Tỷ lệ 1:2).
       + 🚀 **`CHẠM TP2 (Chốt lời toàn bộ)`**: Khi Giá thị trường $\ge$ Giá TP2 (Tỷ lệ 1:3).
       + 🚨 **`CHẠM STOP LOSS (Cắt lỗ bảo vệ vốn)`**: Khi Giá thị trường $\le$ Giá Stop Loss.
  3. **Thao Tác Nhanh (Đóng Vị Thế):**
     - Chọn vị thế cần bán, nhập giá đóng và ghi chú lý do $\rightarrow$ Nhấn **`🔴 Đóng Vị Thế`** để chốt sổ, chuyển trạng thái sang `CLOSED`.
  4. **Kho Lưu Trữ Lệnh Đã Đóng (Closed Trades Archive):**
     - Mở rộng để xem lại toàn bộ lịch sử các lệnh đã đóng trong quá khứ, kiểm nghiệm lại hiệu quả thực tế của phương pháp.

---

#### 🗺️ Tab 9: Xoay Vòng Dòng Tiền Theo Nhóm Ngành (Sector Rotation & RRG)
- **Mục đích:** Xác định "Đồng tiền thông minh (Smart Money) đang đổ vào nhóm ngành nào" trước khi chọn cổ phiếu, dựa trên mô hình **Relative Rotation Graph (RRG)** chuẩn quốc tế.
- **Các tính năng cốt lõi:**
  1. **4 Thẻ Tổng Quan 4 Pha RRG:**
     - 🟢 **`Dẫn Dắt (Leading)`**: `RS > 0` và `Momentum > 0` $\rightarrow$ *Tập trung giải ngân 70% vốn.*
     - 🔵 **`Cải Thiện (Improving)`**: `RS <= 0` và `Momentum > 0` $\rightarrow$ *Ngành vừa tạo đáy, canh mua sớm tại nền.*
     - 🟡 **`Suy Yếu (Weakening)`**: `RS > 0` và `Momentum <= 0` $\rightarrow$ *Đà tăng chững lại, không mua đuổi, canh chốt lời.*
     - 🔴 **`Tụt Hậu (Lagging)`**: `RS <= 0` và `Momentum <= 0` $\rightarrow$ *Dòng tiền rút lui, tạm tránh xa.*
  2. **Ma Trận Biểu Đồ Scatter RRG Tương Tác:**
     - Trục hoành ($X$): Sức mạnh tương đối (`RS-Ratio %`) so với VN-Index.
     - Trục tung ($Y$): Đà tăng tốc (`RS-Momentum` 5 phiên).
     - Tô màu 4 góc phần tư trực quan, rê chuột vào từng điểm ngành để xem chi tiết % cổ phiếu `> MA50`.
  3. **Bảng Xếp Hạng 13 Nhóm Ngành:**
     - Sắp xếp thứ tự ưu tiên dòng tiền kèm khuyến nghị tác chiến cụ thể.
  4. **Top Cổ Phiếu Dẫn Đầu Ngành:**
     - Click chọn vào bất kỳ nhóm ngành nào trong bảng (ví dụ click chọn `Bất Động Sản Dân Dụng` hay `Chứng Khoán`), hệ thống tự động lọc danh sách cổ phiếu trong ngành đó, xếp theo `Mansfield RS` giảm dần kèm nhãn VSA và cung cấp các nút bấm nhanh **`🔍 Soi {Mã}`** để chuyển thẳng sang Tab 1 xem biểu đồ đa tầng.

---

#### 🔍 Tab 10: Đọc Nến Hằng Ngày & Soi Hành Động Giá (Daily Bar-by-Bar Reader)
- **Mục đích:** Bóc tách vi mô cấu trúc từng cây nến hằng ngày, đối chiếu tương quan giữa **Nỗ lực (Khối lượng)** vs **Kết quả (Biên độ giá)** theo chuẩn VSA Tom Williams & Richard Wyckoff.
- **Các tính năng cốt lõi:**
  1. **Bảng Điều Khiển Giải Mã Cây Nến (Selected Candle Decoder Dashboard):**
     - Cho phép chọn bất kỳ phiên giao dịch nào trong 30 phiên gần nhất qua hộp chọn ngày hoặc mặc định phiên mới nhất.
     - **4 Thẻ Metric Định Lượng:**
       * `Giá Đóng Cửa & Biến Động`: Giá đóng, % tăng/giảm, loại nến (Tăng/Giảm), Open, High, Low.
       * `Biên Độ (Spread) vs MA20`: Biên độ giá, tỷ lệ so với MA20 Spread, phân loại (`Rộng đột biến >1.3x`, `Bình thường`, `Nén siêu hẹp <0.8x`), tỷ lệ thân nến (Body %).
       * `Khối Lượng (Vol) vs MA20`: Khối lượng giao dịch, tỷ lệ so với MA20 Vol, phân loại (`Cực đại >1.8x`, `Bùng nổ >1.4x`, `Bình thường`, `Cạn kiệt <0.75x`), % thay đổi vol so với phiên trước.
       * `Vị Trí Đóng Cửa & Râu Nến`: Vị trí đóng cửa Close Position (0% - 100%), phân loại vùng (`Đóng sát đỉnh >70%`, `Đóng giữa thân 30-70%`, `Đóng sát đáy <30%`), % râu trên và % râu dưới.
     - **Khung Callout Nhãn VSA & Diễn Giải Hành Vi Cung Cầu Smart Money:**
       * Hiển thị nhãn VSA nhận diện tự động (`LPS`, `SOS`, `Test Cung`, `No Supply`, `No Demand`, `EVR-D`, `EVR-A`, `Upthrust`, `Stopping Volume`...).
       * Đoạn văn bản tiếng Việt phân tích chuyên sâu: Tương quan Nỗ lực vs Kết quả (Effort vs Result), sự từ chối giá (Rejection / Wick), áp lực bán/mua và khuyến nghị hành động tác chiến cụ thể cho nhà đầu tư.
  2. **Bảng Tra Cứu Nhật Ký Nến 30 Phiên Gần Nhất (Bar-by-Bar Log Table):**
     - Hiển thị bảng tương tác với đầy đủ các cột: `Ngày`, `Đóng Cửa`, `% Thay Đổi`, `Biên Độ (Spread)`, `Tỷ Lệ Spread`, `Khối Lượng (CP)`, `Tỷ Lệ Vol`, `Vị Trí Đóng`, `Râu Trên`, `Râu Dưới`, `Ký Hiệu VSA`, `Tín Hiệu VSA`, `Diễn Giải Hành Vi`.
     - Sắp xếp phiên mới nhất lên đầu bảng, hỗ trợ người dùng tra cứu nhanh lịch sử biến động cung cầu của cổ phiếu.

---

#### 🛡️ Tab 11: Cổ Phiếu Đề Kháng & Dẫn Sóng (Dynamic Resilient Leaders)
- **Mục đích:** Săn tìm các "Siêu Cổ Phiếu" thể hiện sức đề kháng vượt trội trước các nhịp rung lắc, giảm điểm của thị trường chung (VN-Index), nâng đáy sớm (Higher Low) và cạn kiệt nguồn cung khi điều chỉnh để sẵn sàng bùng nổ dẫn sóng khi thị trường cân bằng.
- **Bố cục 4 khu vực nghiệp vụ:**
  1. **Thanh Điều Khiển Chu Kỳ & Bộ Lọc Thanh Khoản Linh Động:**
     - Tùy chọn 2 chế độ nhận diện: `Tự động theo nhịp chỉnh VNI gần nhất` (tự động phát hiện đỉnh Swing High 1,774 điểm ngày 2026-10-23 và đáy sâu nhất 1,699 điểm ngày 2026-11-03) hoặc `Tùy chọn mốc đỉnh VNI (Date Input)` cho phép nhà đầu tư chọn ngày bất kỳ.
     - **Thanh trượt Thanh khoản TB tối thiểu (Vol MA20):** Kéo từ `50,000` đến `1,000,000 CP/phiên` (Mặc định `150,000 CP/phiên`, step 25k CP) loại bỏ toàn bộ cổ phiếu rác.
     - **Hộp chọn Sàn giao dịch:** `Tất cả`, `Chỉ HOSE & HNX`, `Loại bỏ UPCoM` (đọc chuẩn từ `symbols.json` FireAnt).
     - Banner Metric thời gian thực: Mốc Đỉnh VNI, Mốc Đáy VNI, Mốc Hiện Tại, Tổng số phiên VNI giảm đỏ, % Biến động ròng & Max Drawdown của VN-Index.
     - Thanh trượt tùy chỉnh Tỷ lệ giữ nhịp tối thiểu (Mặc định `60%`).
     - Nút kích hoạt: **`🚀 Tầm Soát Danh Mục Kháng Thị Trường`**.
  2. **Bảng Báo Cáo Xếp Hạng Đề Kháng (Interactive Data Editor):**
     - Xếp hạng toàn bộ cổ phiếu đạt chuẩn, phân loại 3 nhóm: `🔥 Siêu Dẫn Sóng (Leader)` (kèm điều kiện thanh khoản thực tế $\ge 150k$ CP & $\ge 2.0$ tỷ VNĐ), `💪 Khỏe Hơn Thị Trường`, `⚠️ Yếu / Bán Bù (Eliminated)`.
     - Tích hợp cột checkbox **`⭐ Chọn Radar`** ngay đầu bảng: Cho phép nhà đầu tư tick chọn trực tiếp từng mã hoặc hàng loạt mã để lưu vào Radar T+5.
     - Đầy đủ 16 cột chỉ số được chuẩn hóa format sạch sẽ: `⭐ Chọn Radar`, `Mã CP`, **`Sàn`**, `Phân Loại Dòng Tiền`, `Giá Hiện Tại`, **`Khối Lượng (CP)`**, **`Tỷ Lệ Vol (Vol/MA20)`**, **`GTGD TB 20P (Tỷ)`**, `Tỷ Lệ Giữ Nhịp (%)` (`{val:.1f}%`), `Số Phiên Kháng / Phiên VNI Đỏ`, `% Biến Động Nhịp` (`{val:+.2f}%`), `Hiệu Suất Vượt VNI (Alpha)` (`{val:+.2f}%`), `Đáy Sau Cao Hơn`, `Mansfield RS`, `Tín Hiệu Nến VSA`, `Cạn Cung Khi Chỉnh`.
     - Thanh hành động linh động: Nút lưu hàng loạt `⭐ Lưu [X] Mã Đã Tick Vào Radar T+5` hoặc lưu nhanh mã đơn lẻ (tự động lấy mốc $T+0$ và giá của phiên đang xem, gán nhãn `LIVE` hoặc `REPLAY`), và nút `🚀 Chọn Làm Mã Phân Tích`.
  3. **Khu Vực "Radar Theo Dõi Động (Kiểm Chứng Bán Bù vs Bứt Phá)":**
     - **Tự động nhận diện ngữ cảnh:** Hiển thị **Banner Tím (`🧪 CHẾ ĐỘ REPLAY LỊCH SỬ`)** khi xem ngày quá khứ và **Banner Xanh (`🟢 CHẾ ĐỘ LIVE RADAR`)** khi ở thời gian thực.
     - **Bộ lọc 3 nhóm danh mục:** `Tất cả`, `🧪 Kiểm Nghiệm Quá Khứ (Replay)` và `🟢 Theo Dõi Thực Chiến (Live)`.
     - **Nút hành động dọn dẹp:** Nút **`🧹 Dọn Dẹp Mã Đã Vi Phạm (Bán Bù)`** tự động loại bỏ toàn bộ các mã gãy nền/gãy MA20 khỏi Radar, và nút **`🗑️ Xóa`** từng mã.
     - **Thẻ theo dõi vi mô:** Hiển thị chi tiết Giá neo $T+0$, MA20 neo, Ngưỡng hỗ trợ đáy, Giá hiện tại, % Lãi/Lỗ, Đỉnh nhịp, Đáy nhịp, Chu kỳ $T+X$ phiên và Trạng thái tự động:
       * `🚀 BỨT PHÁ DẪN SÓNG (T+{X})`: Tăng $\ge +5\%$ hoặc nổ nến SOS.
       * `❌ BÁN BÙ / LOẠI BỎ (T+{X})`: Thủng đáy hỗ trợ hoặc gãy MA20 Vol $\ge 1.2x$.
       * `⏳ ĐANG THỬ LỬA (T+{X})`: Giữ nền giá an toàn trên MA20.
  4. **Biểu Đồ So Kèo Trực Quan Đa Tầng (Stock vs VN-Index):**
     - Dựng 2 tầng biểu đồ nến đồng bộ trục thời gian giữa Cổ phiếu đang chọn và VN-Index kèm đường `MA20`.
     - Tự động phủ dải màu đỏ mờ (Vertical Shaded Bands) trên tất cả các phiên VN-Index giảm điểm, giúp nhà đầu tư nhìn thấy ngay lập tức phản ứng giữ giá hoặc xanh ngược dòng của siêu cổ phiếu.

---

### 5.3. Bảng Tóm Tắt Ý Nghĩa & Hành Động Với 9 Nhãn Nến VSA Wyckoff

| Nhãn Trên Biểu Đồ | Tên Đầy Đủ | Dấu Hiệu Nhận Biết Cốt Lõi | Hành Động Giao Dịch Khuyến Nghị |
| :---: | :--- | :--- | :--- |
| 🟢 **`LPS`** | **LPS (Sau SOS)** *(Last Point of Support)* | Nhịp chỉnh `1–8` phiên sau cây nến nổ `SOS`; giữ vững trên `35%` thân nến SOS, Vol cạn kiệt dốc xuống (`Vol Slope < 0` & `< 0.85x MA20`) và xuất hiện nến `No Supply` / `Test Cung`. | **Điểm Mua Chuẩn & An Toàn Nhất:** Giải ngân vị thế chính, đặt Stop-loss ngay dưới đáy cây nến SOS (hoặc `-5%`). |
| 🟢 **`SOS`** | **SOS / Breakout** *(Sign of Strength)* | Nến tăng thân rộng (`> 1.3x`), đóng cửa sát đỉnh (`>= 75%`), Khối lượng bùng nổ (`>= 1.5x MA20`). | **Mua Bứt Phá (Breakout):** Giải ngân khi nến SOS vượt qua vùng nền **VCP Pivot**, hoặc đưa vào Watchlist chờ nhịp rũ **LPS** kế tiếp. |
| 🔵 **`TEST`** | **Test Cung** *(Test for Supply)* | Giá nhúng xuống dưới đáy phiên trước trong phiên rồi rút chân đóng cửa nửa trên (`>= 45%`), thanh khoản cạn (`< 0.75x MA20`). | **Mua Thăm Dò Tại Nền (30% - 50% vị thế):** Thường là phiên kiểm tra cung cuối cùng ngay trước khi cổ phiếu nổ **SOS**. |
| 🔵 **`NS`** | **No Supply** *(Nến Cạn Cung)* | Nến giảm/điều chỉnh thân hẹp (`<= 0.8x`), đóng cửa nửa dưới/giữa nhưng Vol cạn kiệt (`< 0.75x MA20`) và thấp hơn phiên trước. | **Tín Hiệu Tích Lũy Tốt:** Nguồn cung bán ra đã cạn trong nhịp rũ; chuẩn bị sẵn sàng giải ngân khi có dòng tiền mồi vào. |
| 🟠 **`ND`** | **No Demand (Tăng thiếu cầu)** | Nến tăng hoặc giữ giá (`close >= open`, `close >= prev_close`), biên độ hẹp (`< 0.85x`), Vol cạn kiệt (`< 0.75x MA20` & `< prev_vol`), không phải nến rút chân Test Cung. | **Cảnh Báo Bull-trap / Thiếu Cầu:** Smart Money không tham gia đẩy giá; thận trọng không mua đuổi nhịp hồi yếu. |
| 🟡 **`SV`** | **Stopping Volume** *(Khối lượng Dừng Giảm)* | Nến giảm sau nhịp rơi nhưng Vol nổ cực đại (`> 1.8x MA20`) kèm rút chân (`> 40%`). | **Quan Sát Tạo Đáy:** Tổ chức bắt đầu hấp thụ lực bán tháo; chờ thêm phiên `Test Cung` khối lượng thấp để mua. |
| 🔴 **`UT`** | **Upthrust / Climax** *(Bẫy Tăng Giá)* | Vượt đỉnh 10 phiên trong phiên nhưng bị bán dội ngược đóng cửa sát đáy (`< 35%`) kèm Vol lớn (`>= 1.5x MA20`). | **Cảnh Báo Rủi Ro Cao:** Tuyệt đối không mua đuổi (FOMO); chủ động chốt lời hoặc hạ tỷ trọng. |
| 🔴 **`EVR-D`** | **EVR - Phân phối ngầm (Dumping)** | Vol rất lớn (`>= 1.5x MA20`) nhưng thân nến hẹp (`<= 0.8x`), xuất hiện ở vùng đỉnh 60 phiên (`close >= 0.95 * High_60`) hoặc cách xa `MA50` (`> 1.15x MA50`). | **Cảnh Báo Xả Hàng Ngầm Tại Đỉnh:** Nỗ lực đẩy giá lớn nhưng bị lực cung tổ chức chặn bán quyết liệt; hạn chế mua mới, ưu tiên bảo toàn lãi. |
| 🔵 **`EVR-A`** | **EVR - Hấp thụ cung (Absorption)** | Vol rất lớn (`>= 1.5x MA20`) nhưng thân nến hẹp (`<= 0.8x`), xuất hiện ở vùng nền tích lũy hoặc gần `MA20/MA50`. | **Tín Hiệu Gom Hàng / Hấp Thụ Cung:** Smart Money âm thầm hấp thụ toàn bộ lượng cung trôi nổi tại vùng nền hoặc chân cản; theo dõi chặt để mua khi xuất hiện `Test Cung` / `LPS`. |

---

### 5.4. Quy Trình 6 Bước Lọc Cổ Phiếu & Giải Ngân Thực Chiến Mỗi Ngày (Daily Workflow)

Để đạt hiệu quả cao nhất trong giao dịch thực tế, bạn có thể áp dụng quy trình 6 bước sau mỗi ngày (sau 15h00 khi dữ liệu FireAnt EOD đã cập nhật):

- **Bước 1 — Lọc danh mục cổ phiếu giữ vững xu hướng Uptrend dài hạn (Tab 7):**
  Vào **Tab 7 (`📈 Cổ Phiếu Trên MA100 & MA200`)**, quét các mã có `Giá > MA50 > MA100 > MA200` hoặc vừa bứt phá vượt lên trên MA100/MA200 để loại bỏ ngay từ đầu các cổ phiếu đang trong xu hướng giảm (Downtrend / dưới MA200).
- **Bước 2 — Xác định nhóm cổ phiếu tạo đáy dẫn dắt sớm hơn VN-Index (Tab 5):**
  Vào **Tab 5 (`🚀 Cổ Phiếu Tạo Đáy Trước VN-Index`)**, quét xem những cổ phiếu nào đã dừng rơi và tạo đáy trước thị trường chung `>= 3 phiên` (tô màu xanh ngọc đậm) và giữ vững đáy.
- **Bước 3 — Kiểm tra sự đồng thuận của Khối ngoại & Cầu chủ động (Tab 4):**
  Vào **Tab 4 (`🌊 Bộ Lọc NN Mua Ròng & Cầu Chủ Động Tuần`)**, lọc các cổ phiếu đang được Nước ngoài mua ròng và có Cầu chủ động (`Đặt Mua > Đặt Bán`) dẫn đầu trong 5 phiên gần nhất.
- **Bước 4 — Bắt điểm mua chuẩn VSA + VCP + Mansfield RS (Tab 3):**
  Vào **Tab 3 (`🔍 Bảng Quét Tín Hiệu VSA - VCP`)**, lọc các cổ phiếu xuất hiện tín hiệu **`LPS (Sau SOS)`**, **`Test Cung`**, **`No Supply`**, **`EVR - Hấp thụ cung (Absorption)`** hoặc **`SOS / Breakout`** có `Mansfield RS > 0`.
- **Bước 5 — Kiểm tra Đa khung thời gian & Biểu đồ 4 tầng (Tab 1 & Tab 2):**
  Đưa mã cổ phiếu lọt qua bộ lọc lên **Tab 1 & Tab 2** để kiểm tra:
  - Khung tuần (`W1`) có đang trong xu hướng tăng và `Mansfield RS > 0` không?
  - Có xuất hiện nến cảnh báo `Upthrust (UT)`, `EVR - Phân phối ngầm (EVR-D)` hay `No Demand (ND)` hay `Phân kỳ âm CVD` gần đó không?
  - Kiểm tra độ dốc khối lượng `Vol Slope < 0` ở các nhịp điều chỉnh để đảm bảo cạn cung thực sự.
- **Bước 6 — Quản trị rủi ro, Đi tiền & Kiểm tra Xác suất Backtest (Tab 1 & Tab 6):**
  - Ngay tại **Tab 1**, mở công cụ **Tính toán Quy mô Lệnh & Quản trị Rủi ro**: Nhập Tổng NAV và % rủi ro tối đa (mặc định 1.5%) để nhận ngay khối lượng cổ phiếu lô 100 tối ưu cùng kế hoạch giải ngân 4 bước.
  - Sang **Tab 6 (`🎯 Backtest & Thống Kê Xác Suất`)** để kiểm tra lịch sử Win Rate và Realized R:R của mã đó:
    - **Cắt lỗ (Stop Loss):** Tự động bảo vệ tài khoản nếu thủng đáy cây nến SOS / LPS hoặc chạm ngưỡng `-5%` (tối đa không quá `-8%`).
    - **Chốt lời từng phần (Take Profit):** Chốt lời `50%` vị thế khi chạm **`TP1 (+7%)`** (tỷ lệ 1:2) để khóa lợi nhuận, và nắm giữ `50%` vị thế còn lại hướng tới **`TP2 (+15%)`** (tỷ lệ 1:3) trong khung `T+10` đến `T+20`.

---

## 6. Nhật Ký Cập Nhật Phiên Làm Việc Gần Nhất (Session Recap - 10/11/2026)

1. **Khắc Phục Triệt Để Diễn Giải Nến Khi Vol Lớn (src/candle_reader.py):**
   - Bổ sung nhánh xử lý riêng cho các phiên có biên độ rộng và khối lượng lớn (`vol_ratio >= 1.5x` và `spread_ratio > 1.2x`), phân loại chính xác thành **🔥 Dòng tiền lớn gia tăng mạnh (High Volume Expansion)** hoặc **⚠️ Áp lực Cung dội ngược (High Volume Rejection)** thay vì rơi xuống nhãn mặc định "ở mức trung bình".
   - Đã kiểm chứng thực tế trên cổ phiếu `DIG` (các phiên 05/11 và 06/11 hiển thị chính xác hành vi bùng nổ Vol).

2. **Tái Cấu Trúc Toàn Diện Phân Hệ AI Thành Hệ Thống Đa Tác Nhân (Multi-Agent System):**
   - Xây dựng package [`src/agents/`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/agents) gồm:
     * `BaseAgent` (`base_agent.py`): Giao thức chuẩn hóa Abstract Base Class.
     * `QuantDiagnostician` (`agent_quant_diagnostician.py`): Agent 1 trích xuất Fact Sheet 100% số học thuần túy.
     * `WyckoffStrategist` (`agent_wyckoff_strategist.py`): Agent 2 & 3 nhận thức đa chiều (Góc nhìn thuận & Phản biện rủi ro).
     * `ExecutiveReporter` (`agent_executive_reporter.py`): Agent 4 chốt khuyến nghị, khóa 4 tham số và xuất báo cáo.
   - Hỗ trợ xuất bản báo cáo ra file Markdown (`.md`) và file Microsoft Word (`.docx`).

3. **Cập Nhật Giao Diện Streamlit Hiện Đại (app.py & src/ai_narrator.py):**
   - Nâng cấp widget `"🤖 Trợ Lý Đa Tác Nhân (Multi-Agent System): Phân Tích Cung Cầu Chuyên Sâu"` trên cả **Tab 1** và **Tab 10**.
   - Bổ sung giao diện thẻ Metric 4 tham số giao dịch khóa chặt, 4 tab bóc tách chuyên sâu và 2 nút bấm tải báo cáo trực tiếp.

4. **Tự Động Hóa Bộ Não Tri Thức Kế Thừa (src/knowledge_base/):**
   - Khởi tạo sẵn 2 Ca Mẫu Bẫy Giá Thất Bại (`CASE_BULLTRAP_FAILED_BREAKOUT` và `CASE_FALSE_TEST_BREAKDOWN`) cùng ca mẫu thành công chuẩn trong `playbook_cases.json`.
   - Xây dựng module `AutoPlaybookAuditor`: tự động ghi nhận phân tích ngầm vào hàng đợi `pending_evaluations.json`, tự động kiểm chứng hiệu quả giá thực tế sau T+10..T+20 phiên để đóng gói thành ca mẫu mới.
   - Cơ chế tự đào thải FIFO duy trì giới hạn tối đa 5 ca Thành công và 3 ca Bẫy giá để chống phình to token Prompt.
   - Tự động kích hoạt kiểm chứng khi mở App và hiển thị Widget "🧠 Trạng Thái Bộ Não Playbook" tại Tab 10.

5. **Nâng Cấp Bảng Bar-by-Bar 18 Cột Dòng Tiền & Tính Năng Export CSV / Excel (Tab 10 & candle_reader.py):**
   - Mở rộng bảng trích xuất `get_recent_candles_table` từ 13 cột lên **18 cột toàn diện**, tích hợp: `NN Mua Ròng (Tỷ)`, `Cầu Chủ Động (CVD Delta)`, `Mansfield RS`, `Cảnh Báo CVD` (Phân kỳ Âm/Dương) và `Vị Thế MA` (khoảng cách % so với MA20/MA50/MA200).
   - Bổ sung bộ đôi nút tải xuống trực tiếp **📄 Tải Bảng Nến (.CSV)** (chuẩn UTF-8 with BOM hiển thị tiếng Việt hoàn hảo trên Excel) và **📊 Tải Bảng Nến (.XLSX)** (định dạng mở rộng openpyxl).
   - Đồng bộ hóa Fact-Sheet của Agent 1 (`agent_quant_diagnostician.py`): bổ sung mảng `daily_flow_timeline` của 5 phiên gần nhất để Agent 2 (Gemini) phân tích trực diện tương quan dòng tiền khối ngoại và volume delta.

6. **Chuẩn Hóa Logic Bảng Tham Số Phòng Thủ & Câu Chữ Khối Ngoại (agent_executive_reporter.py & agent_wyckoff_strategist.py):**
   - Loại bỏ hoàn toàn mâu thuẫn khi khuyến nghị `ĐỨNG NGOÀI PHÒNG THỦ` hoặc `BÁN`:
     * Vùng Mua: chuyển thành `TẠM NGỪNG MUA MỚI (CHỜ TÍN HIỆU CÂN BẰNG NỀN GIÁ)`.
     * Stop Loss: chuyển thành `Ngưỡng Phòng Thủ / Hạ Tỷ Trọng: {structural_invalidation} (Vi phạm đáy gần nhất)`.
     * TP1/TP2: chuyển thành `Vùng Cản Kháng Cự Cần Hạ Tỷ Trọng (MA20): {ma20:.2f}`.
     * Tỷ lệ R:R: chuyển thành `Không áp dụng (Ưu tiên quản trị rủi ro & giữ tiền mặt)`.
   - Chuẩn hóa thuật ngữ dòng tiền khối ngoại trên toàn hệ thống (`agent_quant_diagnostician.py`, `agent_wyckoff_strategist.py`, `ai_narrator.py`):
     * Nếu `val < 0`: Hiển thị dứt khoát `Khối ngoại bán ròng mạnh mẽ: {abs(val):.2f} tỷ VNĐ ({abs(fn_shares):,.0f} CP)`.
     * Nếu `val > 0`: Hiển thị `Khối ngoại gom mua ròng tích cực: +{val:.2f} tỷ VNĐ (+{fn_shares:,.0f} CP)`.
     * Loại bỏ triệt để hiện tượng sai ngữ nghĩa "mua ròng -X tỷ VNĐ".

   - Tinh chỉnh phân loại đa chiều các phiên nổ Vol (`shock_vol_bars` tại `agent_wyckoff_strategist.py`):
     * Nếu `pct_change > 0` và `close_pos >= 0.55`: Diễn giải là **"Dòng tiền lớn chủ động hấp thụ và kéo giá"** trong Góc nhìn Thuận (Bullish).
     * Nếu `pct_change < 0` (đặc biệt khi giảm sâu $\le -3\%$ hoặc $close\_pos \le 0.30$): Tuyệt đối không gọi là đẩy giá, mà chuyển sang Góc nhìn Phản biện (Risk Critic) diễn giải là **"Áp lực Bán tháo quyết liệt (Panic Selling / Heavy Dumping), phe Bán hoàn toàn áp đảo đẩy giá rơi tự do"**.
     * Khắc phục triệt để lỗi lặp chuỗi khối ngoại trong Fact Sheet tại `agent_executive_reporter.py` (loại bỏ cụm ngoặc đơn bị lặp số cổ phiếu).
   - Nâng cấp Bộ Lọc Ưu Tiên Nến Mới Nhất & Ngưỡng Khối Ngoại Thực Chiến:
     * Nến mới nhất có nhãn `UT` hoặc râu trên $\ge 50\%$ kèm Vol $\ge 1.5x$: Tự động chặn mua đuổi FOMO, chuyển thành `THEO DÕI NỀN GIÁ / CHỜ NHỊP PULLBACK (LPS)` và hạ Vùng Mua An Toàn xuống thấp hơn giá hiện tại (quanh MA20 hoặc 50% thân nến SOS).
     * Phân tầng ngưỡng giá trị Khối ngoại: Dưới 2 tỷ $\rightarrow$ Trung tính / không đáng kể; $\le -5.0$ tỷ $\rightarrow$ Bán ròng gây sức ép; $\ge 5.0$ tỷ $\rightarrow$ Mua ròng tích cực.

7. **Xây Dựng Phân Hệ Tầm Soát Cổ Phiếu Đề Kháng & Dẫn Sóng (src/resilient_scanner.py & Tab 11):**
   - Xây dựng class `ResilientMarketScanner` tự động nhận diện đỉnh Swing High (2026-10-23, 1,774 điểm) và đáy Swing Low (2026-11-03, 1,699 điểm) của VN-Index hoặc tùy chọn ngày đỉnh linh động.
   - Định lượng tỷ lệ giữ nhịp `resilience_ratio`, số phiên xanh khi VNI đỏ, cấu trúc nâng đáy `Higher Low` (Swing Low 2 > Swing Low 1), cạn cung khi rung lắc, Mansfield RS và phân loại trạng thái: `🔥 Siêu Dẫn Sóng (Leader)`, `💪 Khỏe Hơn Thị Trường`, `⚠️ Yếu / Bán Bù (Eliminated)`.
   - Tích hợp Radar theo dõi động T+5 (`data/resilient_watchlist.json`) với cơ chế tự động kiểm chứng và phân loại `✅ Xác Nhận Dẫn Sóng` vs `❌ Bán Bù / Loại Bỏ` sau 3–5 phiên.
   - Bổ sung Biểu đồ nến so kèo đa tầng giữa Cổ phiếu và VN-Index với các dải màu highlight phiên VNI giảm điểm.
   - Nâng cấp ứng dụng lên **11 Tab nghiệp vụ** chuyên sâu và **16 module src/**.

8. **Tối Ưu Hóa Giao Diện Menu Tương Phản Cao & Khắc Phục Lỗi Runtime (High-Contrast Sidebar & Clean Scoping):**
   - **Tối ưu hóa thị giác Menu Sidebar (High-Contrast Theme):**
     * Khởi tạo file `.streamlit/config.toml` đồng bộ chuẩn Dark Theme (`textColor = #F1F5F9`, `backgroundColor = #0B0E14`, `primaryColor = #00E5FF`).
     * Tái thiết kế toàn bộ 10 mục của `st.radio` (Chế độ vận hành) thành các thẻ lựa chọn sắc nét: Chữ trắng sáng (`#FFFFFF`), cỡ chữ `0.95rem` đậm `600`, đóng khung viền bo tròn 8px, hiệu ứng rê chuột phát sáng Cyan và thẻ được chọn hiển thị nền Gradient Cyan phát quang (`#00E5FF`).
     * Tăng độ sáng và sắc nét cho tiêu đề (`#38BDF8`), nhãn nhập liệu và dòng chú thích (`#CBD5E1`).
   - **Khắc phục lỗi UnboundLocalError (`go.Figure`):**
     * Loại bỏ các lệnh import muộn bên trong hàm `main()`, chuyển toàn bộ `import plotly.graph_objects as go`, `make_subplots`, `io`, `datetime` lên đầu file `app.py` chuẩn PEP 8, giải quyết triệt để lỗi phạm vi biến cục bộ (Local Scope Shadowing).
   - **Khắc phục lỗi NameError (`as_of_date` tại Tab 11):**
     * Định nghĩa đồng bộ `tab11_as_of_date = global_as_of_str if global_as_of_str else None`, đồng bộ mốc ngày phân tích lịch sử từ Sidebar và sử dụng đường dẫn thư mục dữ liệu động `Path(data_dir_input)`.

9. **Tích Hợp Checkbox Trực Tiếp Vào Bảng Xếp Hạng & Bổ Sung Cột Khối Lượng (Tab 11 & resilient_scanner.py):**
   - **Tích hợp cột Checkbox chọn trực tiếp (`⭐ Chọn Radar`):** Chuyển đổi bảng xếp hạng sang chế độ `st.data_editor` tương tác. Cột đầu tiên là hộp kiểm Checkbox cho phép nhà đầu tư tick chọn trực tiếp một hoặc nhiều cổ phiếu tiềm năng ngay trên từng dòng.
   - **Lưu hàng loạt vào Radar T+5 (Batch Actions):** Nút lưu tự động nhận diện số lượng mã đã tick và hiển thị nhãn linh hoạt: `⭐ Lưu [X] Mã Đã Tick Vào Radar T+5`. Khi bấm, hệ thống ghi nhận toàn bộ các mã đã chọn kèm giá tham chiếu và tỷ lệ giữ nhịp vào `data/resilient_watchlist.json`.
   - **Bổ sung 02 cột định lượng khối lượng:** Bổ sung trường dữ liệu **`Khối Lượng (CP)`** (khối lượng khớp lệnh phiên mới nhất) và **`Tỷ Lệ Vol (Vol/MA20)`** giúp nhà đầu tư nắm bắt ngay phiên đó cổ phiếu nổ Vol đột biến hay cạn kiệt thanh khoản.

10. **Chuẩn Hóa Format Dữ Liệu, Lọc Cổ Phiếu Tắt Thanh Khoản & Bộ Lọc Sàn Giao Dịch (Tab 11 & resilient_scanner.py):**
   - **Chuẩn hóa định dạng hiển thị sạch sẽ (Clean Formatting):**
     * Cột `Tỷ Lệ Giữ Nhịp (%)`: Format chuẩn `{val:.1f}%` (ví dụ `75.0%`, `100.0%` thay vì `75.000000`).
     * Cột `% Biến Động Nhịp`: Format chuẩn `{val:+.2f}%` (ví dụ `+2.17%`, `+9.07%` thay vì `2.170000`).
     * Cột `Hiệu Suất Vượt VNI (Alpha)`: Format chuẩn `{val:+.2f}%` (ví dụ `+3.92%`, `+10.82%`).
     * Cơ chế phòng hộ (defensive normalization) tự động chuyển hóa các cột số học cũ trong session_state thành định dạng chuẩn gọn gàng, loại bỏ hoàn toàn hiện tượng hiển thị 6 chữ số thập phân thừa.
   - **Bộ lọc sàn niêm yết linh hoạt (Exchange Filter):**
     * Tự động đọc và giải mã mapping sàn niêm yết từ `Extra/symbols.json` của FireAnt (4,641 mã).
     * Bổ sung hộp chọn `Sàn giao dịch` ngay tại thanh điều khiển đầu Tab 11 với 3 tùy chọn: `Tất cả`, `Chỉ HOSE & HNX`, `Loại bỏ UPCoM`.
     * Bổ sung cột **`Sàn`** (`HOSE`, `HNX`, `UPCOM`) trực tiếp vào bảng kết quả.
   - **Thanh trượt thanh khoản & Cột Giá trị giao dịch:**
     * Thanh trượt **Thanh khoản TB tối thiểu (Vol MA20)**: Cho phép kéo từ `50,000` đến `1,000,000 CP/phiên` (Mặc định chuẩn `150,000 CP/phiên`, bước nhảy 25,000 CP) giúp loại bỏ toàn bộ cổ phiếu rác, thanh khoản ảo.
     * Cột **`GTGD TB 20P (Tỷ)`**: Tính toán chính xác giá trị giao dịch bình quân 20 phiên theo đơn vị Tỷ VNĐ (`round((avg_vol_20 * price_vnd) / 1e9, 2)`), giúp nhận diện ngay các siêu cổ phiếu thu hút dòng tiền tổ chức quy mô lớn.
   - **Loại trừ mã tắt thanh khoản / đình chỉ giao dịch (Inactive Stocks Filter):**
     * Trong nhịp điều chỉnh của thị trường, bắt buộc số phiên có lệnh giao dịch (`volume > 0`) của cổ phiếu phải đạt $\ge 80\%$ tổng số phiên của nhịp.
     * Bắt buộc số phiên giao dịch trong các phiên VN-Index giảm phải đạt $\ge 80\%$ số phiên đỏ.
     * **Điều kiện khắt khe cho nhãn `🔥 Siêu Dẫn Sóng (Leader)`:** Chỉ những mã có thanh khoản thực tế và dòng tiền tổ chức vững vàng (`avg_vol_20 >= 150,000 CP` và `GTGD TB 20P >= 2.0 tỷ VNĐ`) mới được trao danh hiệu Leader; các mã vốn hóa nhỏ sẽ được gắn nhãn `💪 Khỏe Hơn Thị Trường` hoặc `👀 Theo Dõi Thêm`.

11. **Nâng Cấp Toàn Diện Radar Thử Lửa T+5 (Kiến Trúc Lưu Trữ, Phân Tách Live vs Replay & Thuật Toán Audit):**
   - **Kiến trúc lưu trữ đa chiều (`data/resilient_watchlist.json`):**
     * Mỗi bản ghi lưu trữ đầy đủ: `symbol`, `mode` (`"LIVE"` hoặc `"REPLAY"`), mốc ngày neo $T+0$ (`anchor_date`), giá neo (`anchor_price`), giá trị MA20 neo (`anchor_ma20`) và đáy hỗ trợ gần nhất (`swing_low_support`).
     * Khi lưu tại ngày quá khứ (`as_of_date < latest_date`): Tự động gán `mode = "REPLAY"` và lấy ngày của phiên đó làm mốc $T+0$, không dùng thời gian thực của máy tính.
     * Khi lưu tại ngày mới nhất: Gán `mode = "LIVE"`.
   - **Thuật toán kiểm chứng đường đi của giá (`audit_radar_records`):**
     * Đồng bộ chuỗi ngày giao dịch thực tế từ `anchor_date` đến `current_view_date`, đếm chính xác số phiên $T+X$ (`elapsed_bars`).
     * **1. Kích hoạt mua bứt phá (SOS Breakout):** Giá tăng $\ge +5\%$ từ `anchor_price` hoặc xuất hiện nến `SOS` (Vol $\ge 1.4x$ MA20, Close Pos $\ge 70\%$) $\rightarrow$ Gắn nhãn `🚀 BỨT PHÁ DẪN SÓNG (T+{X})`.
     * **2. Loại bỏ vi phạm (Bán bù):** Giá đóng cửa thủng `swing_low_support` hoặc gãy MA20 kèm Vol $\ge 1.2x$ $\rightarrow$ Gắn nhãn `❌ BÁN BÙ / LOẠI BỎ (T+{X})`.
     * **3. Đang kiểm định nền giá:** Vẫn giữ trên MA20 và hỗ trợ $\rightarrow$ Gắn nhãn `⏳ ĐANG THỬ LỬA (T+{X})`.
   - **Giao diện phân tách trực quan (Tab 11 - Streamlit):**
     * Tự động hiển thị **Banner Tím (`🧪 CHẾ ĐỘ REPLAY LỊCH SỬ`)** khi người dùng soi ngày quá khứ, và **Banner Xanh (`🟢 CHẾ ĐỘ LIVE RADAR`)** khi ở thời gian thực.
     * Bộ lọc 3 chế độ: `Tất cả`, `🧪 Kiểm Nghiệm Quá Khứ (Replay)` và `🟢 Theo Dõi Thực Chiến (Live)`.
     * Nút **`🧹 Dọn Dẹp Mã Đã Vi Phạm (Bán Bù)`**: Tự động thanh lọc toàn bộ các mã vi phạm bán bù khỏi danh mục Radar chỉ với 1 click.
     * Nút **`🗑️ Xóa`** từng mã theo mốc neo cụ thể.

12. **Tích Hợp Toàn Diện Bộ Lọc Đỉnh 20P/60P/52W & Vùng Bầu Trời Xanh (Blue Sky Expansion):**
   - **Engine Phân tích Định lượng (`src/vsa_engine.py`):**
     * Bổ sung tính toán đỉnh giá cao nhất: `high_20` (Đỉnh tháng), `high_60` (Đỉnh quý), `high_250` (Đỉnh 52 tuần / All-Time High).
     * Bổ sung các trường đo khoảng cách %: `dist_high_20_pct`, `dist_high_60_pct`, `dist_high_52w_pct`.
     * Gắn cờ logic nhận diện Vượt đỉnh: `is_breakout_20` (chạm/vượt đỉnh tháng hoặc cách <= 1%), `is_breakout_60` (bứt phá đỉnh quý), `is_breakout_52w` (vượt đỉnh 52 tuần).
   - **Bộ lọc Screener & Giao diện Bước 2 (`src/screener.py` & `app.py`):**
     * **Tab 3 (Bảng Quét Tín Hiệu VSA - VCP Toàn Thị Trường):** Bổ sung hộp chọn `🎯 Vị Thế / Cách Đỉnh (20P/60P/52W)` với 8 tùy chọn:
       1. `Tất cả`
       2. `🔥 Vượt Đỉnh 52 Tuần (New 52-Week High)`
       3. `🚀 Vượt Đỉnh Quý (New 60-Bar High)`
       4. `⚡ Vượt Đỉnh Tháng (New 20-Bar High)`
       5. `Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 5%)`
       6. `Tiệm Cận Đỉnh 52 Tuần (Cách đỉnh <= 10%)`
       7. `Tiệm Cận Đỉnh Quý (Cách đỉnh <= 5%)`
       8. `Tiệm Cận Đỉnh Tháng (Cách đỉnh <= 3%)`
     * **Tab 7 (Cổ Phiếu Nằm Trên MA100 & MA200):** Đồng bộ hóa đầy đủ 8 tùy chọn lọc vị thế đỉnh tương tự.
     * **Hiển thị Bảng Dữ Liệu:** Cả 2 bảng Screener đều xuất trực tiếp 3 cột khoảng cách: **`🎯 % Cách Đỉnh 52W`**, **`🚀 % Cách Đỉnh Quý`**, **`⚡ % Cách Đỉnh Tháng`** định dạng số thực `%+.2f%%` cùng nhãn trực quan **`Vị Thế Đỉnh`**.
     * **Tùy chọn Sắp xếp:** Hỗ trợ sắp xếp theo `% Cách Đỉnh 52W Giảm Dần (Gần đỉnh nhất)`, `% Cách Đỉnh Quý Giảm Dần`, `% Cách Đỉnh Tháng Giảm Dần`.
   - **Chấm điểm Confluence Score & Nhận định Tự động (`src/signal_generator.py`):**
     * Bổ sung tiêu chuẩn thứ 6 trong checklist: **`6. Vị Thế Đỉnh 52W (Blue Sky)`**, thưởng tối đa **+5 điểm** cho cổ phiếu vượt đỉnh 52 tuần hoặc tiệm cận đỉnh.
     * Tự động sinh nhận định chuyên gia tôn vinh **Vùng Bầu Trời Xanh (Blue Sky Expansion)** khi giá chính thức vượt đỉnh cao nhất 1 năm qua.

13. **Chuẩn Hóa Cẩm Nang Tín Hiệu VSA Money Flow & Nhận Thức Chu Trình Wyckoff Multi-Agent:**
   - **Bổ sung 03 nhãn định lượng VSA mới (`config.py` & `src/vsa_engine.py`):**
     * **`SPRING` (Rũ bỏ đáy):** $Low < \min(Low_{10P\text{ trước}})$ (nhúng thủng hỗ trợ cục bộ) nhưng $Close \ge \min(Low_{10P\text{ trước}})$ (rút chân ngược trở lại trong phiên), $Close\_pos \ge 0.50$. Hiển thị màu tím hoa cà `#a855f7`.
     * **`TEST_SPRING` (Kiểm định sau Spring):** Xuất hiện trong vòng 1-3 phiên sau cây nến Spring, giá quay lại kiểm tra vùng đáy Spring với thân nến nén hẹp ($Spread \le 0.85\times$) và thanh khoản cạn kiệt ($Vol \le 0.70\times MA20$). Hiển thị ký hiệu `TEST-SP`, màu xanh ngọc `#14b8a6`.
     * **`BC` (Buying Climax - Mua cao trào):** Cổ phiếu đã tăng dốc ($\text{Gain}_{5P} \ge 12\%$), khối lượng bùng nổ cực đại ($Vol \ge 2.2\times MA20$), biên độ rộng nhưng bắt đầu xuất hiện râu trên ($Upper\_wick \ge 25\%$) hoặc vị trí đóng cửa tụt khỏi đỉnh ($Close\_pos \le 0.80$). Ký hiệu `BC`, màu cam đậm `#ea580c`.
     * Đồng bộ vào `TARGET_VSA_SIGNALS`, `SIGNAL_PRIORITY_MAP` và các hộp chọn lọc tín hiệu trong `app.py`.
   - **Nâng cấp Bộ Não Nhận Thức Chu Trình Wyckoff (`src/agents/agent_wyckoff_strategist.py`):**
     * **Chu trình Sức Mạnh (Bullish Lifecycle):** Hấp thụ (EVR-A) $\rightarrow$ Rũ cung (Spring) $\rightarrow$ Test cung (Test-SP) $\rightarrow$ Cạn cung (NS) $\rightarrow$ Cầu thắng (SOS) $\rightarrow$ Bứt phá (JAC) $\rightarrow$ Giữ hỗ trợ (LPS). Agent tự động quét và định vị dứt khoát cổ phiếu đang ở mắt xích nào trong chu trình sức mạnh để định hướng hành động.
     * **Chu trình Phân Phối (Bearish Lifecycle):** Hưng phấn (BC) $\rightarrow$ Không tiến (EVR-D) $\rightarrow$ Phân phối ngầm $\rightarrow$ Vượt đỉnh thất bại (UT) $\rightarrow$ Cạn cầu (ND) $\rightarrow$ Gãy hỗ trợ $\rightarrow$ Đảo chiều đỉnh. Agent tự động đối soát các mắt xích cảnh báo phân phối để đưa ra góc nhìn phản biện sắc bén (Devil's Advocate).
     * Nhúng đồng bộ vào cả Lõi Suy Luận Độc Lập (Deterministic Engine) và System Instruction của Gemini Cognitive Engine.

14. **Tích Hợp Sổ Tay Checklist Tác Nghiệp 5 Bước Tại Sidebar Trái (`app.py` & `quy_trinh_khai_thac_co_phieu.md`):**
   - **Khung mở rộng tiện ích (Expander):** Ngay dưới mục chọn Hành trình tác chiến SOP tại Sidebar trái, tích hợp sẵn hộp kiểm tiện ích **`📋 CHECKLIST TÁC NGHIỆP 5 BƯỚC`** giúp nhà đầu tư rà soát kỷ luật trước khi mở lệnh:
     * *Bước 1 (Xu hướng & Ngành):* Đèn giao thông VNI & Pha RRG ngành dẫn dắt.
     * *Bước 2 (Tầm soát dẫn sóng):* Săn mã kháng VNI, bộ lọc VSA/VCP (LPS, Test Cung, Spring) và lưu Radar T+5.
     * *Bước 3 (Phân tích đa tầng & AI):* Soi nến Bar-by-Bar (Volume Delta) và chạy Multi-Agent đối soát phản biện rủi ro.
     * *Bước 4 (Đi tiền & Rủi ro):* Định cỡ vị thế $\le 1.5\%$ NAV, cắt lỗ $\le 7-8\%$, khóa tỷ lệ $R:R \ge 1.5 : 1$.
     * *Bước 5 (Sổ lệnh thực chiến):* Lưu vị thế vào Sổ giao dịch và bám sát đèn báo chốt lời TP1/TP2 hoặc cắt lỗ SL.
   - **Đồng bộ hóa tài liệu quy trình tác chiến:** Cập nhật toàn diện [quy_trinh_khai_thac_co_phieu.md](file:///d:/Antigravyti/Kiemcom_chungkhoan/quy_trinh_khai_thac_co_phieu.md) đồng bộ cấu trúc 12 nhãn nến VSA và bảng checklist thực chiến.

15. **Khắc Phục Triệt Để 4 Mâu Thuẫn Logic Giữa Giao Diện UI, Quản Trị Rủi Ro & Phân Hệ Multi-Agent:**
   - **Chuẩn Hóa Ngữ Nghĩa Văn Bản (`src/signal_generator.py`):**
     * Tách riêng hoàn toàn:
       - Nhóm tín hiệu tích cực: `Test Cung`, `No Supply`, `LPS`, `Spring`, `Test-SP`, `SOS`, `EVR-A`.
       - Nhóm tín hiệu cảnh báo suy yếu: `No Demand (ND)`, `Upthrust (UT)`, `EVR-D`, `Buying Climax (BC)`.
     * Triệt tiêu hoàn toàn mâu thuẫn câu chữ: Tuyệt đối không đưa các nến tích cực như `Test Cung`, `No Supply` vào câu cảnh báo rủi ro cao.
   - **Đồng Bộ Hóa 100% Bộ 3 Tham Số Giá (Entry, SL, TP1) Giữa WebApp & Báo Cáo Agent 4 (`src/agents/`, `src/risk_manager.py`):**
     * Trong Agent 1 (`agent_quant_diagnostician.py`): Tích hợp trực tiếp thuật toán dò đáy kỹ thuật `suggest_sl_from_vsa` từ `src.risk_manager`, tính toán và đóng gói `risk_metrics`, `confluence_score`, `ui_action` vào Fact Sheet định lượng.
     * Trong Agent 4 (`agent_executive_reporter.py`): Đọc trực tiếp `risk_metrics` từ Fact Sheet để khóa chặt các tham số `entry_price`, `sl_price`, `tp1_price`, `tp2_price`. Đảm bảo các con số hiển thị trong Báo cáo Word (.docx) và Markdown (.md) trùng khớp 100% từng chữ số với 3 Thẻ Metric trên đầu Giao diện WebApp.
   - **Khóa Logic Công Cụ Quản Trị Rủi Ro Theo Khuyến Nghị Kỹ Thuật (`app.py` & `src/risk_manager.py`):**
     * Trong `render_risk_management_tool`:
       - Khi khuyến nghị rơi vào `⚠️ CẢNH BÁO HẠ TỶ TRỌNG` hoặc `🔴 BÁN / ĐỨNG NGOÀI`:
         + Tự động đổi tiêu đề expander sang: `🛡️ Kế Hoạch Quản Trị Phòng Thủ & Hạ Tỷ Trọng Vị Thế — {symbol} (Defensive Risk Management)`.
         + Hiển thị banner cảnh báo rủi ro và khóa chiều mua.
         + Ẩn hoàn toàn nút "Lưu vị thế này vào Sổ Giao Dịch" để ngăn chặn nhà đầu tư mua sai nguyên tắc.
         + Kích hoạt hàm `generate_defensive_plan`, chuyển đổi bảng 4 bước mua sang **Bảng Kế Hoạch Quản Trị Phòng Thủ 4 Bước Chuẩn Kỷ Luật** (Bước 1: Ngừng mua mới / Giữ tối đa tiền mặt $\rightarrow$ Bước 2: Bán hạ tỷ trọng margin về 0% $\rightarrow$ Bước 3: Đặt chặn lãi bảo toàn vốn tại ngưỡng Stop Loss $\rightarrow$ Bước 4: Tất toán vị thế nếu giá vi phạm ngưỡng phòng thủ).
       - Chỉ hiển thị Bảng Kế Hoạch Mua Giải Ngân 4 Bước khi khuyến nghị là `MUA MẠNH`, `MUA THĂM DÒ` hoặc `THEO DÕI NỀN GIÁ (CANH MUA PULLBACK)`.
   - **Đồng Thuận Khuyến Nghị Hành Động (Action Mapping Consensus):**
     * Khi Confluence Score $\le 40$ hoặc thị trường Đèn Đỏ + xuất hiện nến No Demand (ND): Cả Giao diện UI (`signal_generator.py`) và Giám Đốc Điều Hành Agent 4 (`agent_executive_reporter.py`) bắt buộc đồng thuận kết luận: `CẢNH BÁO HẠ TỶ TRỌNG / PHÒNG THỦ NỀN GIÁ` với cờ phòng thủ `is_defensive = True`.

16. **Nâng Cấp & Sửa Lỗi Triệt Để Phân Hệ Sức Khỏe Thị Trường (Market Regime & Độ Rộng Thị Trường):**
   - **Chuẩn hóa hàm tìm Benchmark VN-Index (`src/market_regime.py`):**
     * Tự động tìm nạp theo thứ tự ưu tiên: `index/VNINDEX.dat`, `stock/VNINDEX.dat`, `index/^VNINDEX.dat`, `VNINDEX.csv`, `VN-INDEX.csv` và fallback qua các bộ đọc hệ thống. Đảm bảo 100% tải thành công đầy đủ 6.400 phiên lịch sử của VN-Index và log cảnh báo rõ ràng nếu kho dữ liệu thiếu file.
   - **Thuật toán đếm Ngày Phân Phối 25 phiên chuẩn William O'Neil:**
     * Quét đúng 25 phiên gần nhất tính đến `as_of_date`. Xác định chính xác phiên giảm điểm ($\le -0.20\%$) đi kèm khối lượng gia tăng ($Volume > Volume_{t-1}$).
     * Kích hoạt cơ chế tự động xóa ngày phân phối nếu chỉ số sau đó có phiên tăng vượt đỉnh cao nhất của ngày phân phối $\ge 5.0\%$ hoặc đã trôi qua 25 phiên giao dịch.
   - **Tối ưu tốc độ đo Độ Rộng Thị Trường (`calculate_market_breadth`):**
     * Quét 100 cổ phiếu thanh khoản cao, chỉ đọc tối đa 60 thanh nến và bỏ qua orderflow phụ (`max_bars=60`, `include_orderflow=False`) giúp hoàn tất việc quét toàn thị trường trong chưa đầy 0.75 giây.
     * Tính toán chính xác số mã và tỷ lệ `% CP > MA20`, `% CP > MA50`, `% CP > MA200`, đảm bảo `total_valid > 0` và triệt tiêu hoàn toàn lỗi nuốt dữ liệu trả về `0.0%`.
   - **Đồng bộ hóa giao diện và triệt tiêu lỗi hiển thị 0 ngày phân phối (`app.py`):**
     * Cung cấp các alias đồng bộ giữa backend và frontend: `dist_days` $\leftrightarrow$ `dist_days_count`, `above_ma50_pct` $\leftrightarrow$ `pct_above_ma50`, `above_ma20_pct` $\leftrightarrow$ `pct_above_ma20`.
     * Tại Sub-tab *'🚦 Sức Khỏe Thị Trường VN-Index (Market Regime)'*, hiển thị trọn vẹn Header Card Đèn Giao Thông kèm 4 thẻ metric thực tế (Số ngày PP, % CP > MA50, % CP > MA20, Mẫu khảo sát) và Bảng danh sách chi tiết các ngày phân phối kèm ngày, điểm số, độ sụt giảm và tỷ lệ Vol.

17. **Khắc Phục Lỗi Lưu Vị Thế & Tự Động Chuyển Sang Bước 5 Sổ Lệnh Thực Chiến (`src/risk_manager.py` & `app.py`):**
   - **Triệt tiêu lỗi `KeyError: 'rr_tp1'`:**
     * Bổ sung đầy đủ 2 trường `rr_tp1` và `rr_tp2` vào dictionary kết quả trả về của `calculate_position_size(...)` trong `src/risk_manager.py`.
     * Sử dụng phương thức an toàn `pos_res.get('rr_tp1', 2.0)` trong `app.py`, ngăn ngừa hoàn toàn ngoại lệ truy cập key.
     * Tích hợp cơ chế tự động nạp lại module `importlib.reload(src.risk_manager)` tại đầu `app.py` để Streamlit không bao giờ giữ hàm cũ trong RAM.
   - **Tự động chuyển tiếp thông minh sang BƯỚC 5: Sổ Lệnh Thực Chiến:**
     * Khi người dùng bấm *"📝 Lưu vị thế này vào Sổ Giao Dịch"* tại Bước 3 hoặc Bước 4, hệ thống lưu ngay vị thế vào `portfolio_positions.csv` và tự động kích hoạt `st.session_state["pending_sop_mode"] = "💼 BƯỚC 5: Sổ Lệnh Thực Chiến"` kèm `st.rerun()`.
     * Giao diện lập tức chuyển thẳng sang Bước 5 để người dùng duyệt và quản lý vị thế vừa mở với thông báo xác nhận thành công rõ ràng.
   - **Khắc phục lỗi UnboundLocalError tại nút Thêm vào Radar Thử Lửa:**
     * Khởi tạo sớm biến `latest_system_date_str` và `latest_system_date_ts` ngay từ đầu hàm `main()` để toàn bộ 11 Tab đều truy cập an toàn, triệt tiêu lỗi `UnboundLocalError` khi người dùng bấm *"⭐ Thêm vào Radar Thử Lửa (BƯỚC 2)"* tại Sub-tab Xoay Vòng Dòng Tiền Ngành.
     * Bổ sung thông báo `st.success` trực quan xác nhận đã lưu cổ phiếu vào Radar thành công.

18. **Nâng Cấp Nhận Diện Nến Kéo Trần & Chuẩn Hóa Phân Hệ Đa Tác Nhân (Multi-Agent System):**
   - **Nâng cấp nhận diện nến Bùng Nổ Kéo Trần / Hấp Thụ Mở Rộng (`src/candle_reader.py`):**
     * Phiên tăng trần biên độ rộng (>= +5.0%), đóng cửa sát đỉnh (>= 85% biên độ) và khối lượng đột biến (>= 1.2x MA20) được định tuyến sang nhãn `ABS-EXP` ("Bùng nổ kéo trần / Đẩy giá quyết đoán - Absorption Expansion"), giải phóng khỏi nhánh giằng co bình thường.
   - **Khóa cứng duy nhất 1 mức Stop Loss giữa Mục 1 và Mục 3 Báo Cáo Điều Hành (`src/agents/agent_executive_reporter.py`):**
     * Đồng bộ biến `invalidation_price = fact_sheet.get('sl_price', default_sl)`. Loại bỏ hoàn toàn sự sai lệch giữa Bảng Tham Số Giao Dịch Mục 1 và Mục 3 Risk Critic (khớp 100%).
     * Chuẩn hóa Header Báo cáo DOCX & Markdown sang chế độ Phòng Thủ (`is_defensive = True`) khi khuyến nghị là Cảnh Báo Hạ Tỷ Trọng.
   - **Sửa lỗi ngữ nghĩa Downtrend & Nhận diện Khối ngoại đảo chiều mua gom (`src/agents/agent_wyckoff_strategist.py`):**
     * Nếu `close_now < ma20` và `close_now < ma50`: Cảnh báo dứt khoát *"⚠️ Cấu trúc kỹ thuật suy yếu (Kênh dưới MA)"*, triệt tiêu lỗi ghi "cấu trúc vững chắc" khi cổ phiếu đang gãy trend.
     * Tự động phát hiện và biểu dương tín hiệu Khối ngoại đảo chiều mua gom tích cực ngắn hạn (> 10 tỷ/phiên ở 2-3 phiên gần nhất) dù chu kỳ 20 phiên vẫn ghi nhận bán ròng.
   - **Siết chặt logic định vị Chu trình Wyckoff & Ưu tiên Nổ nến SOS / ABS-EXP:**
     * **Ưu tiên nổ nến bứt phá gần nhất:** Nếu trong 2 phiên gần nhất có nến `SOS` / `ABS-EXP` hoặc tăng >= +3.5% kèm Vol >= 1.3x MA20 và giá giữ trên MA20, hệ thống ưu tiên định vị ngay *"🎯 **Định vị Chu trình Sức Mạnh Wyckoff: Cầu thắng / Bứt phá khỏi nền rũ (SOS / Jump Across the Creek - JAC)**"*, triệt tiêu hiện tượng cổ phiếu đã nổ 2 cây nến đẩy giá cực mạnh (như PVD) nhưng lại bị rơi vào nhánh Test Spring cũ.
     * Nến SOS xuất hiện cách đây > 5 phiên VÀ giá hiện tại < MA20: Định vị chuẩn xác *"🎯 Định vị Chu trình: Nhịp thoái lui kiểm định thất bại / Gãy kênh hỗ trợ ngắn hạn (Post-SOS Breakdown)"*.
     * Xuất hiện Spring hoặc Test Spring trước đó nhưng giá bị bán thủng đáy nến Spring (`close_now < spring_low` hoặc thủng MA ngắn hạn): Cảnh báo nghiêm khắc *"⚠️ Cảnh báo Bẫy Rũ Bỏ Thất Bại (Failed Spring / Structural Breakdown)"*.
   - **Chuẩn hóa chuỗi câu từ Khối ngoại & Triệt tiêu lồng lặp:**
     * Loại bỏ hoàn toàn hiện tượng lồng ghép chuỗi `*(Lưu ý: Dù chu kỳ bán ròng, Khối ngoại...)*` nhiều lần bên trong nhau.
     * Tách riêng chuỗi giá trị giao dịch định lượng sạch và chỉ xuất dòng ghi chú đảo chiều mua gom ngắn hạn một lần duy nhất dưới dạng bullet point độc lập trong cả Fact Sheet, Báo cáo Markdown và Báo cáo DOCX.

19. **Tích Hợp Tính Năng Định Lượng "Tạo Đáy 2 Sớm Hơn VN-Index (Higher Low / Double Bottom)":**
   - **Lõi định lượng phân kỳ đáy (`src/resilient_scanner.py`):**
     * Xây dựng hàm `detect_higher_low_divergence`: Phân tách 10-20 phiên gần nhất thành 2 phân đoạn đáy: Đáy swing trước (Low_{t-k}) và Đáy gần nhất (Low_t).
     * Công thức phân kỳ: Cổ phiếu giữ đáy hoặc nâng đáy (Low_t >= 0.99 * Low_{t-k}) trong khi VN-Index thủng đáy mới (Low_{vni, t} < 0.995 * Low_{vni, t-k}).
     * Tự động gắn nhãn `tracking_status = "🌟 TẠO ĐÁY 2 SỚM (HIGHER LOW)"`, cấp `priority = 1`, bổ sung cột `is_higher_low` và cột huy hiệu `"🌟 Đáy 2 Sớm"` (`"🌟 Đáy 2 Cao Hơn VNI"`).
   - **Tự động truyền Fact Sheet & Phân tích Đa Tác Nhân (`src/agents/`):**
     * `QuantDiagnostician`: Tự động nạp benchmark VN-Index và truyền `is_higher_low`, `is_hl_divergence` vào `trend_metrics` và `fact_sheet`.
     * `WyckoffStrategist`: Tại Mục 2 (Góc nhìn Thuận Cung Cầu - Bullish View), tự động xuất gạch đầu dòng phân tích:
       > • 💎 **Dấu ấn dòng tiền đỡ giá sớm (Higher Low Divergence):** Trong khi chỉ số VN-Index tiếp tục thủng đáy thiết lập mức thấp mới, cổ phiếu đã giữ vững thành công vùng hỗ trợ đáy cũ và hình thành đáy sau cao hơn (Higher Low). Đây là đặc trưng điển hình của nhóm Cổ phiếu Dẫn dắt (Leader) sẵn sàng bứt phá đầu tiên khi thị trường chung chững lại đà giảm.
   - **Đồng bộ giao diện UI trực quan (`app.py`):**
     * **Bước 2 (Radar Đề Kháng / Tab 11):** Bổ sung cột `🌟 Đáy 2 Sớm` vào bảng dữ liệu tương tác; tự động hiển thị **Khung Banner Màu Xanh Lục (Success Badge Callout)** nổi bật trên đầu bảng khi quét được các mã tạo đáy 2 sớm.
     * **Bước 1 (Sector Leaders / Soi nhanh Dòng Dẫn):** Thẻ Metric 3 đồng bộ hiển thị `🌟 Đáy 2 Cao Hơn VNI (Higher Low)`.

20. **Thuật Toán Vùng Hấp Thụ Nền Giá Đa Phiên (`ABS-CLUSTER`) & Vá Lỗi Nến Trần/Sàn Cứng (`src/vsa_engine.py`, `src/candle_reader.py`):**
   - **Phát hiện Cụm Hấp Thụ sau Bán Tháo (`detect_multi_bar_absorption_cluster`):**
     * Sau phiên bán tháo mạnh (Panic Bar $T_0$: `pct_change <= -2.0%` và `vol_ratio >= 1.2x` trong 5 phiên), theo dõi cửa sổ hồi 1–4 phiên giữ vững đáy (`min(low) >= low_T0 * 0.995`) kèm lũy kế Cầu Chủ Động dương (`cum_cvd_delta > 0`).
     * Khi phiên hiện tại tăng điểm đóng cửa cao nhưng thanh khoản thấp (`vol_ratio < 0.85x`), tự động gán nhãn **`ABS-CLUSTER (Hấp thụ nền đa phiên)`** kèm diễn giải chi tiết số phiên giữ đáy và lượng CP hấp thụ.
   - **Sửa lỗi `Spread = 0` khi nến Trần/Sàn cứng (`High == Low == Close`):**
     * Khi `raw_spread == 0` nhưng `abs(pct_change) >= 1.5%`, tự động tính `spread = abs(close - prev_close)`, `close_pos = 100%` (trần) hoặc `0%` (sàn), `upper_wick = lower_wick = 0.0`, và bổ sung nhánh **Tăng kịch trần / Tiết cung dư mua (Locked Ceiling Drive)** khi `vol_ratio < 1.2x`.

21. **Kịch Bản Hành Động Phiên Kế Tiếp (`Next-Session Forward Triggers`), Chẩn Đoán Chỉ Số & Vá Nhất Quán Số Liệu (`src/signal_generator.py`, `src/candle_reader.py`, `src/agents/`):**
   - **Next-Session Forward Triggers (`generate_next_session_triggers`):**
     * Tự động tính 3 nhánh kịch bản hành động phiên kế tiếp (Breakout kèm ngưỡng Vol cả ngày `1.35x` & trước 11h30 `0.60x`, Pullback Test `<= 0.70x`, Cancel/Stop Loss) đồng bộ trên `Fact Sheet`, Báo cáo Markdown/DOCX của Agent 4 và giao diện Card 3 cột tại Tab 1 `app.py`.
     * Khắc phục triệt để lỗi biên trên Vùng Pullback khi `close_now < ma20`: khóa bất biến `pullback_high <= close_now` (không kéo lên MA20 nằm phía trên).
   - **Chẩn đoán Chỉ số Thị trường (`VNINDEX`/`VN30`) & Độ rộng rổ VN30:**
     * Bổ sung `get_market_breadth_stats()` thống kê số mã tăng/giảm/giảm >= 2% của 30 mã VN30 (có cache theo ngày).
     * Khi chỉ số giảm nhẹ (`-2.0% < pct_change < 0%`) với `volume < prev_volume` và `vol_ratio < 0.85x`: gán nhãn **`TEST-PULLBACK (Lùi kiểm tra cung)`** kèm thống kê VN30 và kịch bản lấy lại Pivot swing low.
   - **Lọc nhiễu `dump_shocks` & Vá Nhất Quán R:R / Buy Zone (`agent_wyckoff_strategist.py`, `agent_quant_diagnostician.py`, `agent_executive_reporter.py`):**
     * Bỏ qua các phiên `EVR-A` hoặc `abs(pct_change) < 1.0%` khỏi cảnh báo `Panic Selling`, đếm đúng `len(dump_desc)`.
     * Chuẩn hóa tỷ lệ R:R tính trực tiếp từ giá trị tuyệt đối (`round(abs(tp - entry) / max(abs(entry - sl), 0.01), 1)`) định dạng `"{rr_tp1} : 1"`, khóa bất biến `stop_loss < buy_zone_low <= buy_zone_high <= entry`.

22. **Hệ Thống Gửi Thông Báo Tự Động Đa Kênh Telegram & Email (`src/notifier.py`, `run_daily_scan.py`, `src/ai_narrator.py`):**
   - Xây dựng `AlertNotifier` đọc cấu hình `.env` (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_SERVER`, `SENDER_EMAIL`, `SENDER_PASSWORD`, `RECEIVER_EMAIL`) với cơ chế **Graceful Fallback** (thiếu token hoặc lỗi mạng chỉ ghi `logger.warning`, không làm gián đoạn luồng chính).
   - Triển khai script `run_daily_scan.py` tự động quét `VNINDEX` + Watchlist, bắn kịch bản phiên kế tiếp qua Telegram và xuất báo cáo `reports/Bao_Cao_Wyckoff_*.docx` gửi kèm qua Email; tích hợp thêm nút gửi Email trực tiếp trên giao diện `src/ai_narrator.py`.

23. **Lightweight Hotfix Chuẩn Hóa Kịch Bản Phiên Kế Tiếp & Cảnh Báo Bẫy Kéo Giá Trong Phiên (`src/signal_generator.py`, `src/candle_reader.py`, `src/notifier.py`):**
   - **Chuẩn hóa Kịch bản 1 & Kịch bản 2 khi `close_now < ma20` (`src/signal_generator.py`):**
     * Kịch bản 1 (`breakout_trigger`): Khi giá dưới MA20, tách riêng tiêu đề **`1. Điều Kiện Xem Xét Lại Vị Thế (Reversal SOS)`**, diễn giải rõ *"Giá vượt dứt khoát mốc cản ngắn hạn `{breakout_price}` để hướng về kiểm định trục MA20 (`{ma20}`)..."* (loại bỏ hoàn toàn lỗi ghép câu lặp). Khi `close_now >= ma20`, dùng **`1. Kịch Bản Mua Bứt Phá (SOS Continuation)`**.
     * Kịch bản 2 Phòng thủ (`pullback_trigger`): Khi `close_now < ma20`, tính vùng hồi kỹ thuật hướng lên cản MA20 với `rebound_low = round(min(rebound_high, close_now * 1.01), 2)` và `rebound_high = round(min(ma20, close_now * 1.035), 2)`, khắc phục triệt để lỗi hiển thị vùng hồi thấp hơn giá hiện tại.
   - **Cảnh Báo Bẫy Kéo Râu Trên Trong Phiên (`detect_failed_push_alert`, `check_intraday_push_risk`):**
     * Tự động phát hiện khi cổ phiếu kéo xanh trong phiên (`>= +0.8%` / `+1.0%`) nhưng thanh khoản sáng tụt áp (`< 45%–50%` định mức MA20 Vol) ở bối cảnh dưới MA20 hoặc có râu trên dài (`>= 50%`) trong 3 phiên gần nhất.
   - **Gửi cảnh báo Telegram kèm Debounce (`AlertNotifier.send_intraday_risk_alert`):**
     * Tự động bắn tin nhắn cảnh báo `[CẢNH BÁO BẪY KÉO GIÁ / RÂU TRÊN]` qua Telegram và chống spam tối đa 1 lần cho mỗi mã trong cùng 1 phiên giao dịch.

24. **Hotfix Biên Giá Chỉ Số (`VNINDEX`/`VN30`) & Thứ Tự Mốc Kháng Cự Kịch Bản 1 (`src/signal_generator.py`):**
   - **Sửa nghịch lý biên giá Chỉ số (`is_index_symbol`):**
     * Kịch bản 1: Tách rõ `close_now >= ma20` (giữ MA20 và vượt `recent_swing_high`) vs `close_now < ma20` (vượt cản ngắn hạn hướng về MA20), loại bỏ hoàn toàn câu *"lấy lại mốc Pivot swing low"* khi giá hiện tại đã nằm trên Pivot.
     * Kịch bản 2 (Cân bằng giằng co): Tính `c2_low = round(max(pivot_swing_low + 1.0, close_now * 0.99), 2)` và `c2_high = round(max(close_now * 1.005, c2_low + close_now * 0.01), 2)`, đảm bảo dải giá bao trùm `close_now` và biên dưới luôn lớn hơn `pivot_swing_low`.
   - **Sắp xếp thứ tự kháng cự tăng dần khi `close_now < ma20`:**
     * Trên cả 3 nhánh (`is_index_symbol`, `is_defensive`, cổ phiếu thường), tính `near_res = round(min(cản, ma20), 2)` và `far_res = round(max(cản, ma20), 2)` để câu diễn giải luôn đi từ mốc thấp lên mốc cao (ví dụ: vượt trục MA20 `1,678.04` hướng về cản đỉnh gần `1,689.23`).

25. **Tính Năng Chạy Tự Động Phân Tích Đa Tầng Hàng Loạt (`src/batch_exporter.py` & `app.py`):**
   - Bổ sung Sub-tab **`⚡ Chạy Hàng Loạt Danh Mục (Batch Multi-Agent)`** ngay trong **Bước 3: Phân Tích Đa Tầng & AI**.
   - Hỗ trợ chọn danh mục từ 3 nguồn: **Quick Watchlist (`data/watchlist.json`)**, **Radar Đề Kháng (`data/resilient_watchlist.json`)**, hoặc **Nhập tay danh mục tùy chỉnh** (kèm nút lưu nhanh vào Watchlist), đồng bộ mốc **`as_of_date`** từ Sidebar (hỗ trợ cả Replay quá khứ).
   - Tự động chạy tuần tự (cô lập lỗi từng mã bằng `try...except`) với `lookback=20` và bảng nến `30 phiên` (18 cột chuẩn `utf-8-sig`), lưu cặp file `Bao_Cao_Wyckoff_{SYMBOL}_{DATE}.md` + `{DATE}_export_{SYMBOL}.csv` vào `exports/batch_{DATE}/`, đóng gói **`Batch_Audit_{DATE}.zip`** kèm bảng tóm tắt nhanh, nút tải `.ZIP` và nút tải lẻ `.MD`/`.CSV` từng mã.

26. **Hệ Thống Tự Động Hóa Khép Kín Cuối Ngày — Daily End-of-Day Auto-Pilot (`src/daily_autopilot.py`, `app.py`, `run_daily_scan.py`):**
   - **Bộ Lọc Phễu Tự Động 3 Tầng (`auto_select_top_candidates`, mặc định `top_n=10`):**
     * Tầng 1: Ngành `Leading`/`Improving`, `Vol MA20 >= 150,000 CP`, `GTGD TB 20P >= 3.0 tỷ VNĐ`.
     * Tầng 2: `Mansfield RS > 0` VÀ (`Higher Low == True` hoặc `Close > MA50`).
     * Tầng 3: Tín hiệu VSA tích cực trong 3 phiên gần nhất (`LPS`, `SOS`, `Test Cung`, `No Supply`, `Spring`, `Test-SP`, `EVR-A`, `ABS-EXP`, `ABS-CLUSTER`) và **Veto Rule** loại ngay mã có phiên giảm `<= -2.5%`, `Close Pos <= 25%`, `Vol > 1.0x MA20` trong 5 phiên gần nhất.
   - **Hợp nhất Batch & Đồng bộ Google Drive:** Tự động gom `VNINDEX` + Vị thế `OPEN` (`portfolio_positions.csv`) + `watchlist.json` + Top `top_n` Phễu Tự Động $\rightarrow$ chạy `run_batch_multi_agent_export` $\rightarrow$ đồng bộ sang `Du_Lieu_Chung_Khoan_Hang_Ngay/{MÃ_CP}/` và lưu **Tờ Trình Kế Hoạch Hành Động Ngày Mai (`Ke_Hoach_Hanh_Dong_{YYYY-MM-DD}.md`)** gồm 3 phần A (VN-Index & NAV tối đa), B (Mệnh lệnh từng vị thế đang cầm), C (Top cơ hội giải ngân mới & Vol sáng `< 11h30`).
   - **Giao diện & Lịch chạy tự động:** Tại Bước 3 $\rightarrow$ Sub-tab 4 (`app.py`), bổ sung ô `st.number_input("Số lượng cổ phiếu Top lọc tự động", 3..20, value=10)` và nút **`🤖 Chạy Auto-Pilot Toàn Diện`**; cập nhật `run_daily_scan.py --autopilot` chạy qua Windows Task Scheduler sau 15h15 và gửi tóm tắt Phần A & B qua Telegram/Email.

27. **Refactor Đợt 1 — Vá Lõi Định Lượng VSA, Veto Rule, 52W Breakdown & Đồng Bộ Tham Số (`src/vsa_engine.py`, `src/candle_reader.py`, `src/signal_generator.py`, `src/daily_autopilot.py`, `src/agents/`):**
   - **Siết chặt điều kiện `LPS (Sau SOS)` & `Intraday Guard`:** Yêu cầu `close_pos >= 0.45`, `upper_wick_pct < 0.40`, giữ trục `MA20` (`>= 0.99 * MA20`); khi `vol_ratio < 0.25`, tự động gắn hậu tố `[Chờ chốt phiên]` cho các nhãn cạn cung (`LPS`, `No Supply`, `Test Cung`).
   - **Bộ quy tắc 3-Check Cạn Cung & Veto Rule (`evaluate_supply_exhaustion_3check`):** Kiểm tra `vol_decay_ok`, `support_hold_ok`, `has_absorption_trace`, và kích hoạt `veto_triggered = True` nếu có phiên sau `P_base` giảm `<= -2.5%`, `close_pos <= 0.25`, `vol_ratio > 1.0`. Khi `veto_triggered == True`, `WyckoffStrategist` tự động thực hiện **State Override** sang `⚠️ Tái kiểm định cung (Bước 3 - Veto Rule Triggered)`.
   - **Bộ lọc phủ quyết 52 tuần (`is_breakdown_52w`, `range_pos_52w`, `dist_low_52w_pct`, `ma200_slope`):** Chặn cứng mã gãy đáy 52W khỏi Top ứng viên bắt đáy, siết điều kiện khi `range_pos_52w <= 25%`, và thêm cảnh báo `[CẢNH BÁO GÃY KÊNH 52W/MA200 - KHÔNG TRUNG BÌNH GIÁ XUỐNG]` tại Phần B của Auto-Pilot.
   - **Khóa điều kiện `Failed Spring / Structural Breakdown`:** Chỉ kích hoạt khi `close_now < spring_low` **VÀ** `close_now < p_base_low` (không báo giả chỉ vì `close_now < ma20`).
   - **Unified Parameter Protocol:** Khóa cứng công thức R:R theo `entry_price` và đồng bộ `Buy Zone` theo `Next-Session Action Triggers` (đã chạy kiểm thử hồi quy Pass 100% trên `VNINDEX`, `CTS`, `SZC`, `VHM`).

28. **Pipeline Đồng Bộ FireAnt EOD Qua Google Drive Cho Streamlit Community Cloud (`scripts/sync_eod_to_drive.py`, `src/cloud_sync.py`, `config.py`, `app.py`, `requirements.txt`, `.gitignore`):**
   - **Đóng gói EOD (`scripts/sync_eod_to_drive.py`):** Tự động dò ổ Google Drive (`_detect_local_gdrive_root()`, hỗ trợ cả ổ `Z:\Du_Lieu_Chung_Khoan_Hang_Ngay`), nén `AmiBroker/EOD/index`, `stock`, `foreign`, `supplydemand` và `Extra/symbols.json` (**4,657 files**, ~106.95 MB) thành `cloud_eod/eod_latest.zip`.
   - **Đồng bộ Cloud (`src/cloud_sync.py`, `config.py`, `app.py`):** Tự động phân biệt Local (`D:\Du lieu FireAnt`, giữ nguyên 100% logic cũ) và Cloud (`/tmp/fireant_eod`), tải `eod_latest.zip` qua `gdown` từ `GDRIVE_EOD_FILE_ID` (`st.secrets` hoặc `os.getenv`, tự tách ID từ URL chia sẻ), tích hợp nút **`🔄 Cập nhật dữ liệu Drive`** trên Sidebar và vá triệt để lỗi cache rỗng `_SYMBOLS_CACHE` / `cached_scan_symbols`.
   - Đã kiểm chứng thực tế trên **`https://kiemcom-chungkhoan.streamlit.app/`**: đồng bộ thành công **1,556 mã**, phiên mới nhất `2026-12-17`, **0 lỗi**.

29. **Tối Ưu Giao Diện Responsive Cho iPhone / Mobile (`app.py`):**
   - Chuyển `initial_sidebar_state="auto"` để tự thu gọn Sidebar trên màn hình nhỏ trong khi vẫn mở sẵn trên máy tính.
   - Bổ sung `@media (max-width: 768px)` CSS: tự động xuống hàng cột và thẻ chỉ số, thanh Tab 5 Bước SOP vuốt ngang mượt trên iOS, nút bấm `min-height: 42px`, input `font-size: 16px` chống Safari tự zoom khi nhập mã, hỗ trợ thêm ra màn hình chính iPhone (**Add to Home Screen**).

30. **Sub-tab 6: Tổng Hợp Hội Tụ Đa Bộ Lọc (`src/confluence_matrix.py`, `app.py`) & 3 Cột Chất Lượng Nền Giá (`src/screener.py`):**
   - **Confluence Matrix (Sub-tab 6, Bước 2):** Tự động hợp nhất kết quả từ 5 `st.session_state` (`resilient_scan_df`, `screener_results`, `early_reversal_results`, `weekly_flow_results`, `ma100_200_results`) và hỗ trợ kéo-thả `.csv` fallback; chấm điểm `Hội tụ` / `Tỷ lệ` / `Nguồn khớp`, gắn cờ Veto (`Xả`, `Phân kỳ Âm CVD`, `Nến cảnh báo`, `Thanh khoản mỏng`, `Penny`), lọc tương tác, đẩy nhanh sang Watchlist (`add_to_watchlist`), copy sang Batch Bước 3 và xuất `.CSV` (`utf-8-sig`).
   - **3 Cột Chất Lượng Nền Giá trong `run_market_screener`:** Bổ sung `VCP Chuẩn Sách` (`>=3` nhịp & nhịp cuối `<= 5%`), `Nền Phẳng (Flat Base)` (30P biên độ `<= 15%`, cách đỉnh 52W `>= -10%`, `Close >= MA50`), và `MA200 Dốc Lên` ngay cạnh `Trạng Thái VCP` / `Biên Độ Co Hẹp` mà không làm thay đổi logic lọc cũ.

31. **Vá Toàn Diện 5 Nhóm Lỗi Kiểm Toán `@audit-danh-muc` (`P0–P2`, Commit `db25930`) & Tối Ưu Cloud Sync:**
   - **[P0] Veto T0 & SOS vượt đỉnh UT (`agent_executive_reporter.py`):** Khóa cứng khuyến nghị sang `CẢNH BÁO HẠ TỶ TRỌNG / THOÁT VỊ THẾ` khi T0 kích hoạt Veto (`<= -2.5%`, `Close Pos <= 25%`, `Vol > 1.0x`), và xóa cảnh báo giả Upthrust khi T0 là nến `SOS` sạch (`Close Pos >= 90%`, `Upper Wick <= 10%`).
   - **[P0] Nhãn Hỗ trợ/Kháng cự MA20 & Kịch bản 3 (`agent_executive_reporter.py`, `signal_generator.py`):** Khi `Close >= MA20` gắn nhãn **`Vùng Hỗ Trợ Động (MA20)`**; khi `Close < MA20`, Kịch bản 3 ràng buộc theo `Stop Loss` / đáy nền gần nhất thay vì *"đánh mất MA20"*.
   - **[P1] Chuẩn hóa `R:R`, `Blue Sky Expansion`, Đếm Tăng/Giảm/Tham chiếu & Fix `NaN` CSV:** Ràng buộc `is_breakout_52w = (Close >= High_52W) & (Close >= High_60D)`; tách đếm phiên `up_bars_count / down_bars_count / flat_bars_count` (`agent_quant_diagnostician.py`); đảm bảo `Stop_Loss >= Structural_Invalidation`; bổ sung `GTGD TB 20P (Tỷ)`, `Vol Ratio (D1)`, `% Cách Đỉnh 52W`, `Phân Kỳ CVD` cho các screener `TD/NN/MA` và `confluence_matrix.py`.
   - **[P2] Siết chặt VSA/CVD (`vsa_engine.py`, `orderflow.py`):** `LPS (Sau SOS)` yêu cầu `Close Pos >= 50%` và `Close >= MA20`; `No Supply` yêu cầu `Close Pos >= 35%` (tách `<= 30%` & `volume_delta < 0` thành `No Demand / Giằng co thiếu cầu`); `Phân kỳ Dương (Hấp thụ Cầu)` yêu cầu `Close Pos >= 50%` hoặc `Lower Wick >= 50%`.
   - **Cloud Sync (`cloud_sync.py`, `sync_eod_to_drive.py`):** Bổ sung `ttl=1800` (tự làm mới 30 phút), fallback tải `drive.usercontent.google.com` (`confirm=t`), và ghi đè in-place vào `eod_latest.zip` để Google Drive Desktop luôn giữ nguyên `FILE_ID`.

32. **Mở Rộng Batch Multi-Agent Bước 3 — Chọn Kết Hợp Đa Nguồn Từ Bước 2 (`app.py`, Commit `f3047a9`):**
   - Đồng bộ tự động danh sách mã từ 6 tab Bước 2 vào `st.session_state["leader_scan_pools"]` (`resilient_t5`, `vsa_vcp`, `bottom_first`, `foreign_cvd`, `above_ma100_200`, `confluence`), kèm fallback đọc `data/resilient_watchlist.json` và tự gộp `confluence`.
   - Chuyển `st.radio` sang `st.multiselect` (hiển thị kèm số mã từng nguồn), tự động hợp nhất & khử trùng theo thứ tự ưu tiên và cho phép bỏ chọn nhanh từng mã trước khi chạy Batch `.MD`/`.CSV`/`.ZIP`.

33. **Chuẩn Hóa Gemini API Sang `gemini-3.5-flash-lite` & Xử Lý Lỗi 404/429 (`src/agents/agent_wyckoff_strategist.py`, `src/ai_narrator.py`, Commit `f3047a9`):**
   - Thay thế các model đã ngừng hỗ trợ (`gemini-1.5-flash`, `gemini-2.0-flash`, `gemini-1.5-pro`, `gemini-2.5-flash-lite`) bằng **`gemini-3.5-flash-lite`** (hỗ trợ override qua `GEMINI_MODEL` trong `.env` / `st.secrets`), đã test thực tế `"ping"` trả về `200 OK`.
   - **Gặp `404 NotFound`:** Dừng ngay lập tức không retry, hiển thị rõ tên model lỗi trên UI và fallback sang Lõi Định Lượng.
   - **Gặp `429 TooManyRequests`:** Retry tối đa 2 lần (`2s`, `5s`), quá ngưỡng thì dừng nhẹ nhàng báo chạm giới hạn Free tier.

34. **Định Lượng Nền Lỏng (`Wide & Loose`) & Cẩm Nang Quy Trình 6 Bước (`src/screener.py`, `app.py`, Commits `0838419`, `8486570`):**
   - Bổ sung 2 cột **`Độ Chặt Nền`** (`✅ Chặt` / `➖ Trung bình (2/4)` / `⚠️ Lỏng (s/4)`) và **`Chi Tiết Lỏng`** trên cửa sổ 20 phiên gần nhất trong `run_market_screener` (đặt ngay cạnh `Nền Phẳng (Flat Base)`).
   - Thêm `st.sidebar.expander("🧭 Cẩm nang Quy trình 6 Bước")` kèm bảng Markdown 6 bước + `@infographic-con-khi` và block `st.code(...)` copy nhanh các lệnh `@...`.

35. **Hiện Trạng Hệ Thống & Trạng Thái Sẵn Sàng (System Readiness):**
   - Toàn bộ 5 Bước tác chiến SOP, 13 Tab/Sub-tab nghiệp vụ, 21 module `src/`, script `run_daily_scan.py` (kèm `--autopilot`), `scripts/sync_eod_to_drive.py`, phân hệ Multi-Agent 4 tác nhân và phân hệ Tri Thức Tự Động `src/knowledge_base/` hoạt động hoàn hảo, đồng bộ số liệu và logic 100% trên cả **Local (`http://localhost:8501`)** lẫn **Streamlit Community Cloud (`https://kiemcom-chungkhoan.streamlit.app/`)**.

36. **Backlog Kỹ Thuật & Đồng Bộ Ngưỡng Định Lượng (`[CLOSED]`):**
   - `[CLOSED]` **Vol phiên sáng 11h30 (`src/signal_generator.py`):** Tính `sos_vol_morning = round(sos_vol_threshold * 0.50)` từ `sos_vol_threshold = vol_ma20 * 1.35` (tương đương `0.675 * vol_ma20`, đạt đúng `50.0%` ngưỡng nổ).
   - `[CLOSED]` **Đồng nhất `VOL_DRYUP = 0.70` (`config.py`):** Chuẩn hóa `VOL_DRYUP = 0.70` trên toàn hệ thống.
   - `[CLOSED]` **Khóa đồng bộ `Buy Zone` Mục 1 & Kịch bản 2 (`src/signal_generator.py`, `src/agents/agent_executive_reporter.py`):** Ràng buộc `pb_low >= sl_price + 0.1` và dùng chung `(buy_zone_low, buy_zone_high)` từ `risk_metrics` / `next_session_triggers`.
   - `[CLOSED]` **Liệt kê đủ 100% ngày Veto & State Override (`src/vsa_engine.py`, `src/agents/agent_wyckoff_strategist.py`, `src/agents/agent_executive_reporter.py`):** Quét toàn bộ chu kỳ không bỏ sót ngày Veto cũ (`2026-12-08`, `2026-12-10`, `2026-12-21`, ...), ép hạ xuống `Bước 3 (Tái kiểm định cung • VETO = True)` khi `veto_triggered == True` hoặc `rs_slope < -5` kèm khối ngoại bán ròng 3 phiên liên tiếp.

---

## 7. Hướng Dẫn Vận Hành & Khai Thác Từ Xa (Remote Access & Deployment)

Do hệ thống đọc trực tiếp dữ liệu EOD 1.546 mã cập nhật hằng ngày của FireAnt tại `D:\Du lieu FireAnt`, phương án triển khai tối ưu nhất là **giữ máy chủ chạy tại máy tính cá nhân và mở cổng truy cập từ xa an toàn**:

### 7.1. Bốn Kênh Truy Cập Từ Xa & Cloud Đang Hoạt Động:
0. **Kênh 0: Streamlit Community Cloud (Khuyên Dùng 24/7 — Không cần bật máy tính cá nhân):**
   - **Địa chỉ truy cập:** `https://kiemcom-chungkhoan.streamlit.app/`
   - *Ưu điểm:* Chạy trực tiếp trên Cloud 24/7, tương thích tốt cả máy tính lẫn **iPhone Safari** (có thể dùng *Add to Home Screen*). Cuối ngày sau khi FireAnt cập nhật EOD, chạy `python scripts/sync_eod_to_drive.py` trên máy local để đẩy `eod_latest.zip` lên Google Drive, rồi bấm **`🔄 Cập nhật dữ liệu Drive`** ở Sidebar trên Cloud.
1. **Kênh 1: Đường Truyền Internet Toàn Cầu Bảo Mật HTTPS (Cloudflare Tunnel):**
   - **Địa chỉ truy cập trực tiếp:** `https://minister-tennis-covered-patient.trycloudflare.com`
   - *Ưu điểm:* Mở được trên mọi thiết bị (iPhone, iPad, Android, laptop văn phòng) từ bất kỳ đâu qua mạng 4G/5G/Wi-Fi mà không cần mở port modem hay cài thêm phần mềm trung gian.
2. **Kênh 2: Mạng Riêng Ảo Radmin VPN (Máy Đã Cài Sẵn):**
   - **Địa chỉ truy cập:** `http://26.161.220.124:8501`
   - *Ưu điểm:* Tốc độ nội mạng cực nhanh, mã hóa cao cấp giữa các máy tính cùng kết nối vào room Radmin VPN.
3. **Kênh 3: Mạng Nội Bộ (Wi-Fi Gia Đình / Văn Phòng):**
   - **Địa chỉ truy cập:** `http://192.168.1.15:8501`
   - *Ưu điểm:* Dành cho điện thoại hoặc laptop cùng bắt chung một sóng Wi-Fi tại nhà.

### 7.2. Khởi Động Nhanh Bằng 1-Click:
- Khi khởi động lại máy tính, người dùng chỉ cần nhấp đúp vào file [`start_remote.bat`](file:///d:/Antigravyti/Kiemcom_chungkhoan/start_remote.bat) tại thư mục gốc. Hệ thống sẽ tự động bật Streamlit ở chế độ nền và kích hoạt đường truyền Cloudflare Tunnel ngay lập tức.




