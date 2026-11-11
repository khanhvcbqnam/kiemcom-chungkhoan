# 📖 QUY TRÌNH KHAI THÁC & GIAO DỊCH CỔ PHIẾU ĐỊNH LƯỢNG (SOP)
## DỰ ÁN HỆ THỐNG GIAO DỊCH VSA - VCP - WYCKOFF "KIEMCOM_CHUNGKHOAN"

> **Phiên bản tài liệu:** 1.0 (Hệ thống 10 Tab Nghiệp Vụ Hoàn Chỉnh)  
> **Cập nhật lần cuối:** 08/11/2026  
> **Động cơ phân tích:** Dữ liệu EOD 1.546 mã FireAnt MetaKit (Giá, Khối ngoại, Cung cầu Orderflow)  
> **Triết lý cốt lõi:** Phương pháp Top-Down Quantitative Wyckoff & Minervini (Thị Trường Chung $\rightarrow$ Nhóm Ngành $\rightarrow$ Cổ Phiếu $\rightarrow$ Nến Vi Mô $\rightarrow$ Quản Trị Danh Mục)

---

## MỤC LỤC
1. [Sơ Đồ Dòng Chảy Tác Chiến (Quantitative Flowchart)](#1-sơ-đồ-dòng-chảy-tác-chiến-quantitative-flowchart)
2. [Lịch Trình Thực Thi Hằng Ngày (Daily Execution Routine)](#2-lịch-trình-thực-thi-hằng-ngày-daily-execution-routine)
3. [Chi Tiết Quy Trình 6 Giai Đoạn Khai Thác Cổ Phiếu](#3-chi-tiết-quy-trình-6-giai-đoạn-khai-thác-cổ-phiếu)
   - [Giai Đoạn 0: Báo Cáo Sức Khỏe Thị Trường (Market Regime & Đèn Giao Thông)](#giai-đoạn-0-báo-cáo-sức-khỏe-thị-trường-market-regime--đèn-giao-thông)
   - [Giai Đoạn 1: Định Vị Dòng Tiền Ngành & Ma Trận RRG (Tab 9)](#giai-đoạn-1-định-vị-dòng-tiền-ngành--ma-trận-rrg-tab-9)
   - [Giai Đoạn 2: Phễu Lọc Cổ Phiếu Tinh Hoa Toàn Thị Trường (Tab 7, 5, 4, 3)](#giai-đoạn-2-phễu-lọc-cổ-phiếu-tinh-hoa-toàn-thị-trường-tab-7-5-4-3)
   - [Giai Đoạn 3: Thẩm Định Đa Tầng & Chấm Điểm Confluence (Tab 1 & Tab 2)](#giai-đoạn-3-thẩm-định-đa-tầng--chấm-điểm-confluence-tab-1--tab-2)
   - [Giai Đoạn 4: Soi Nến Vi Mô & Bắt Điểm Vào Lệnh Chuẩn (Tab 10)](#giai-đoạn-4-soi-nến-vi-mô--bắt-điểm-vào-lệnh-chuẩn-tab-10)
   - [Giai Đoạn 5: Tính Toán Quy Mô Lệnh & Quản Trị Vị Thế Thực Tế (Tab 1 & Tab 8)](#giai-đoạn-5-tính-toán-quy-mô-lệnh--quản-trị-vị-thế-thực-tế-tab-1--tab-8)
4. [Bảng Cheat-Sheet: 9 Nhãn Nến VSA Wyckoff & Hành Động Giao Dịch](#4-bảng-cheat-sheet-9-nhãn-nến-vsa-wyckoff--hành-động-giao-dịch)
5. [Bảng Checklist 1 Phút Trước Khi Đặt Lệnh (Pre-Flight Checklist)](#5-bảng-checklist-1-phút-trước-khi-đặt-lệnh-pre-flight-checklist)
6. [Nhật Ký Nâng Cấp & Lộ Trình Phát Triển Tương Lai](#6-nhật-ký-nâng-cấp--lộ-trình-phát-triển-tương-lai)

---

## 1. SƠ ĐỒ DÒNG CHẢY TÁC CHIẾN (QUANTITATIVE FLOWCHART)

```mermaid
flowchart TD
    Start(["⏰ 15:15 Hằng ngày: Cập nhật dữ liệu FireAnt EOD"]) --> Step0
    
    subgraph S0 ["GIAI ĐOẠN 0: BỘ LỌC THỊ TRƯỜNG CHUNG"]
        Step0["🚦 Kiểm tra Đèn Tín Hiệu & Ngày Phân Phối VN-Index"]
        Step0 --> CheckRegime{"Đèn màu gì?"}
        CheckRegime -- "🔴 ĐÈN ĐỎ (≥ 5 Ngày PP)" --> ActionRed["🚨 DỪNG MUA MỚI<br>Chốt lời / Hạ tỷ trọng / Phòng thủ tiền mặt"]
        CheckRegime -- "🟡 ĐÈN VÀNG (3 - 4 Ngày PP)" --> ActionYellow["⚠️ Mua thăm dò tỷ trọng nhỏ (30 - 50% NAV)<br>Ưu tiên cổ phiếu VCP chặt chẽ"]
        CheckRegime -- "🟢 ĐÈN XANH (0 - 2 Ngày PP)" --> ActionGreen["✅ MÔI TRƯỜNG AN TOÀN<br>Mở mua 100% tỷ trọng danh mục"]
    end

    ActionGreen --> Step1
    ActionYellow --> Step1

    subgraph S1 ["GIAI ĐOẠN 1: ĐỊNH VỊ DÒNG TIỀN THEO NGÀNH (TAB 9)"]
        Step1["🗺️ Ma Trận RRG & 13 Nhóm Ngành"]
        Step1 --> FilterSector["Lọc Ngành ở pha: 🟢 Leading & 🔵 Improving<br>Loại bỏ: 🔴 Lagging & 🟡 Weakening"]
        FilterSector --> PickTopSector["Bấm chọn ngành dẫn đầu ➔ Xem Top cổ phiếu có RS cao nhất"]
    end

    PickTopSector --> Step2

    subgraph S2 ["GIAI ĐOẠN 2: PHỄU LỌC 4 TẦNG (TAB 7, 5, 4, 3)"]
        Step2["1. Tab 7: Stage 2 Uptrend (Giá > MA100 & MA200)"]
        Step2 --> Step2_1["2. Tab 5: Siêu cổ phiếu Tạo Đáy Trước VN-Index (≥ 3 phiên)"]
        Step2_1 --> Step2_2["3. Tab 4: Nước Ngoài Mua Ròng & Cầu Chủ Động Tuần (CVD > 0)"]
        Step2_2 --> Step2_3["4. Tab 3: Điểm nổ VSA (LPS, Test Cung, VCP Breakout)"]
    end

    Step2_3 --> Step3

    subgraph S3 ["GIAI ĐOẠN 3: THẨM ĐỊNH ĐA TẦNG & CHẤM ĐIỂM (TAB 1 & TAB 2)"]
        Step3["🎯 Đọc Thẻ Khuyến Nghị & Phiếu Lệnh Tổng Hợp"]
        Step3 --> ConfluenceCheck{"Confluence Score?"}
        ConfluenceCheck -- "< 60 điểm" --> RejectStock["❌ Loại bỏ / Cho vào Watchlist theo dõi thêm"]
        ConfluenceCheck -- "60 - 74 điểm" --> BuySmall["🟡 MUA THĂM DÒ (30 - 50% vị thế)"]
        ConfluenceCheck -- "≥ 75 điểm" --> BuyStrong["🔥 MUA MẠNH (Đạt chuẩn 5 yếu tố)"]
        BuyStrong --> W1_Check["Kiểm tra Tab 2: W1 Wyckoff Phase & Mansfield RS > 0"]
        BuySmall --> W1_Check
    end

    W1_Check --> Step4

    subgraph S4 ["GIAI ĐOẠN 4: SOI NẾN VI MÔ BAR-BY-BAR (TAB 10)"]
        Step4["🔍 Giải Mã Cấu Trúc Phiên Gần Nhất"]
        Step4 --> WickAnalysis["Bóc tách: Effort vs Result, Close Pos %, Spread vs Vol"]
        WickAnalysis --> ConfirmClean{"Cạn cung / Không có Vol phân phối ngầm?"}
        ConfirmClean -- "Có No Demand / EVR-D / Upthrust" --> AbortBuy["⚠️ Hủy lệnh mua: Xuất hiện áp lực bán ngầm"]
        ConfirmClean -- "Đạt chuẩn Test Cung / LPS / No Supply" --> Step5
    end

    Step5 --> S5_Done

    subgraph S5 ["GIAI ĐOẠN 5: ĐI TIỀN & QUẢN TRỊ VỊ THẾ (TAB 1 & TAB 8)"]
        S5_Done["🧮 Tính Position Sizing (Lô 100 theo 1.5% rủi ro NAV)"]
        S5_Done --> LogOrder["💼 Ghi nhận vào Sổ Lệnh (Tab 8) với Entry, SL, TP1, TP2"]
        LogOrder --> MonitorTrade["🔔 Tự động theo dõi: Chạm TP1 (Bán 50%), Chạm TP2 (Bán hết), Chạm SL (Cắt lỗ)"]
    end
```

---

## 2. LỊCH TRÌNH THỰC THI HẰNG NGÀY (DAILY EXECUTION ROUTINE)

| Khung Giờ | Giai Đoạn Tác Chiến | Thao Tác Cụ Thể Trên Ứng Dụng | Mục Tiêu Đầu Ra |
| :--- | :--- | :--- | :--- |
| **15:15 – 15:45**<br>*(Sau giờ đóng cửa)* | **Quét Thị Trường & Lọc Cổ Phiếu Mới** | 1. Đọc đèn giao thông VN-Index.<br>2. Xem Tab 9 RRG tìm ngành hút tiền.<br>3. Chạy Tab 3, Tab 4, Tab 5, Tab 7. | Lập danh sách ngắn (Shortlist) gồm **3 – 5 mã tiềm năng nhất**. |
| **15:45 – 16:30**<br>*(Phân tích chuyên sâu)* | **Thẩm Định & Lập Kế Hoạch Lệnh** | 1. Soi Tab 1 & Tab 2 (Score $\ge 75$đ).<br>2. Soi Tab 10 kiểm tra nỗ lực vs kết quả.<br>3. Nhập NAV vào công cụ Position Sizing. | Xác định trước: **Giá Entry, Giá SL, Giá TP và Số lượng CP cần mua**. |
| **08:45 – 09:00**<br>*(Trước phiên ATO hôm sau)* | **Rà Soát Pre-Market & Đặt Lệnh** | 1. Đối chiếu tin tức vĩ mô / diễn biến chứng khoán thế giới.<br>2. Cài sẵn lệnh điều kiện (Stop-Limit / OCO nếu có) trên app chứng khoán. | Tâm thế chủ động, không bị cuốn vào bảng điện nhảy giá. |
| **09:00 – 14:30**<br>*(Trong phiên giao dịch)* | **Giám Sát Vị Thế & Khớp Lệnh** | 1. Khi lệnh khớp, vào **Tab 8** nhấn `➕ Thêm Vị Thế` để lưu vào sổ lệnh.<br>2. Quan sát cảnh báo chạm TP1 / TP2 / SL. | Kỷ luật tuân thủ ngưỡng cắt lỗ và chốt lời tự động. |

---

## 3. CHI TIẾT QUY TRÌNH 6 GIAI ĐOẠN KHAI THÁC CỔ PHIẾU

### GIAI ĐOẠN 0: BÁO CÁO SỨC KHỎE THỊ TRƯỜNG (MARKET REGIME & ĐÈN GIAO THÔNG)
* **Vị trí trên giao diện:** Nằm tại phần đầu Sidebar và Thẻ tóm tắt trên đầu trang (Module: [`src/market_regime.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/market_regime.py)).
* **Cơ chế định lượng:**
  - Hệ thống tự động quét 25 phiên giao dịch gần nhất của `VNINDEX`.
  - Một phiên được tính là **Ngày Phân Phối (Distribution Day)** khi:
    $$\Delta \text{Close} \le -0.2\% \quad \text{và} \quad \text{Volume} > \text{Volume}_{t-1}$$
  - Ngày phân phối tự động bị xóa bỏ sau 25 phiên hoặc khi chỉ số bứt phá vượt đỉnh gần nhất $+5\%$.
* **Chiến lược phân bổ tỷ trọng tài sản (Asset Allocation):**
  - 🟢 **ĐÈN XANH (0 – 2 ngày phân phối):** Xu hướng Uptrend được xác nhận. Tỷ lệ phân bổ: **80% - 100% Cổ phiếu / 0% Tiền mặt**.
  - 🟡 **ĐÈN VÀNG (3 – 4 ngày phân phối):** Thị trường bắt đầu có áp lực chốt lời, phân hóa mạnh. Tỷ lệ phân bổ: **50% Cổ phiếu / 50% Tiền mặt**.
  - 🔴 **ĐÈN ĐỎ ($\ge 5$ ngày phân phối):** Phân phối diện rộng, rủi ro điều chỉnh sâu cận kề. Tỷ lệ phân bổ: **0% - 20% Cổ phiếu / 80% - 100% Tiền mặt**. Tuyệt đối không mở vị thế mới!

> *<!-- Placeholder: Chèn ảnh chụp giao diện Khung Đèn Giao Thông VN-Index tại đây -->*

---

### GIAI ĐOẠN 1: ĐỊNH VỊ DÒNG TIỀN NGÀNH & MA TRẬN RRG (TAB 9)
* **Vị trí trên giao diện:** **Tab 9: 🗺️ Xoay Vòng Dòng Tiền & Ngành** (Module: [`src/sector_rotation.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/sector_rotation.py)).
* **Nguyên lý RRG (Relative Rotation Graph):**
  - **Trục hoành ($X$):** $RS\text{-Ratio} = \text{Tỷ số sức mạnh của nhóm ngành so với VN-Index}$ (Chu kỳ 50 phiên).
  - **Trục tung ($Y$):** $RS\text{-Momentum} = \text{Đà tăng tốc của sức mạnh tương đối trong 5 phiên gần nhất}$.
* **Quy tắc chọn nhóm ngành:**
  1. 🟢 **Nhóm Dẫn Dắt (Leading):** $RS\text{-Ratio} > 0$ và $RS\text{-Momentum} > 0$. Đây là các ngành hút tiền mạnh nhất, giá cổ phiếu bứt phá mạnh hơn thị trường chung. **$\rightarrow$ Ưu tiên giải ngân 70% danh mục.**
  2. 🔵 **Nhóm Cải Thiện (Improving):** $RS\text{-Ratio} \le 0$ nhưng $RS\text{-Momentum} > 0$. Dòng tiền thông minh bắt đầu đổ vào sau nhịp tạo đáy dài hạn. **$\rightarrow$ Canh gom sớm tại nền tích lũy.**
  3. 🟡 **Nhóm Suy Yếu (Weakening):** Đã qua giai đoạn tăng nóng, đà tăng chậm lại. **$\rightarrow$ Canh chốt lời từng phần, không mua mới.**
  4. 🔴 **Nhóm Tụt Hậu (Lagging):** Dòng tiền tháo chạy, yếu hơn thị trường chung. **$\rightarrow$ Tuyệt đối tránh xa, không bắt đáy.**
* **Thao tác khai thác:** Nhấp chọn vào nhóm ngành đang ở pha Leading (Ví dụ: `Chứng Khoán`, `Thép`, hay `Bất Động Sản KCN`), bảng phía dưới sẽ liệt kê các cổ phiếu mạnh nhất trong ngành đó xếp theo Mansfield RS giảm dần. Bấm nút **`🔍 Soi {Mã}`** để chuyển thẳng sang Tab 1.

> *<!-- Placeholder: Chèn ảnh chụp Biểu đồ Ma Trận RRG 4 Góc Phần Tư tại đây -->*

---

### GIAI ĐOẠN 2: PHỄU LỌC CỔ PHIẾU TINH HOA TOÀN THỊ TRƯỜNG (TAB 7, 5, 4, 3)
* **Mục tiêu:** Tầm soát từ 1.546 mã nhị phân EOD, chọn ra các viên ngọc quý bằng 4 bộ lọc chuyên biệt:

1. **Bộ Lọc 1 (Tab 7 — Cổ Phiếu Trên MA100 & MA200):**
   - Đảm bảo cổ phiếu nằm trong chu kỳ tăng trưởng trung - dài hạn (Stage 2 Uptrend của Stan Weinstein & Mark Minervini).
   - Điều kiện bắt buộc: $\text{Close} > MA100$ và $\text{Close} > MA200$.
2. **Bộ Lọc 2 (Tab 5 — Cổ Phiếu Tạo Đáy Trước VN-Index):**
   - Dò tìm các "siêu cổ phiếu" có dấu ấn Smart Money đỡ giá: Cổ phiếu ngừng rơi và tạo đáy trước VN-Index $\ge 3$ phiên, bật tăng trở lại trong khi VN-Index vẫn còn đang giảm điểm (`holds_bottom = True`).
3. **Bộ Lọc 3 (Tab 4 — NN Mua Ròng & Cầu Chủ Động Tuần):**
   - Lọc các cổ phiếu có Khối ngoại mua ròng dương mạnh trong 5 phiên gần nhất.
   - Kiểm tra **Volume Delta tích lũy (CVD)** dương: Lực đặt mua chủ động áp đảo lực đặt bán chủ động.
4. **Bộ Lọc 4 (Tab 3 — Bảng Quét Tín Hiệu VSA - VCP):**
   - Quét tín hiệu nổ chuẩn:
     * 🟢 **`LPS (Sau SOS)`**: Điểm tựa mua đẹp nhất, xuất hiện sau cây nến bùng nổ SOS, khối lượng nhịp chỉnh cạn kiệt (`Vol Slope < 0`).
     * 🔵 **`Test Cung` / `No Supply`**: Phiên kiểm tra cung cuối cùng tại nền giá trước khi bứt phá.
     * 🔵 **`EVR-A`**: Nỗ lực hấp thụ nguồn cung trôi nổi tại hỗ trợ.

> *<!-- Placeholder: Chèn ảnh chụp Bảng Quét Screener Tab 3 & Tab 5 tại đây -->*

---

### GIAI ĐOẠN 3: THẨM ĐỊNH ĐA TẦNG & CHẤM ĐIỂM CONFLUENCE (TAB 1 & TAB 2)
* **Vị trí trên giao diện:** **Tab 1: 📊 Phân Tích Đa Tầng** và **Tab 2: ⏱️ Đa Khung Thời Gian W1 vs D1** (Module: [`src/signal_generator.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/signal_generator.py)).

#### A. Khung Chấm Điểm Confluence Score (0 – 100 điểm)
Hệ thống tự động tổng hợp 36 cột dữ liệu định lượng và chấm điểm theo 5 tiêu chuẩn khắt khe:

| Tiêu Chuẩn Đánh Giá | Trọng Số | Điều Kiện Đạt Điểm Tối Đa |
| :--- | :---: | :--- |
| **1. Xu Hướng Giá & Cấu Trúc MA** | **25 điểm** | Giá nằm trên $MA20 > MA50 > MA100 > MA200$ (Stage 2 hoàn hảo). |
| **2. Tín Hiệu VSA & Độ Dốc Khối Lượng** | **25 điểm** | Xuất hiện nến `LPS`, `SOS`, `Test Cung`, `No Supply`; Độ dốc khối lượng điều chỉnh dốc xuống âm (`Vol Slope < 0`). |
| **3. Sức Mạnh Mansfield RS vs VN-Index** | **20 điểm** | Mansfield RS $> 0$ và có hệ số góc dốc lên (Cổ phiếu dẫn đầu thị trường). |
| **4. Cấu Trúc Co Hẹp Biến Động VCP** | **15 điểm** | Đạt mẫu hình VCP từ 2 đến 4 vòng co hẹp ($T_1 > T_2 > T_3$), giá tiệm cận đường Pivot vàng. |
| **5. Dòng Tiền Khối Ngoại & Orderflow CVD** | **15 điểm** | Khối ngoại mua ròng 5 phiên, tỷ lệ Cầu/Cung $> 1.15\times$, không có phân kỳ âm CVD. |

* **Quy tắc ra quyết định:**
  - 🔥 **Từ 75 – 100 điểm (MUA MẠNH):** Hội tụ xuất sắc các tiêu chí định lượng. Giải ngân vị thế chuẩn.
  - 🟡 **Từ 60 – 74 điểm (MUA THĂM DÒ):** Đạt phần lớn tiêu chí nhưng cần chờ xác nhận thêm. Giải ngân 30% - 50% vị thế tại nền.
  - ⚪ **Từ 45 – 59 điểm (THEO DÕI):** Chưa đủ độ hội tụ; đưa vào Quick Watchlist (bấm nút `⭐ Thêm vào Watchlist`).
  - 🔴 **Dưới 45 điểm (BÁN / ĐỨNG NGOÀI):** Cổ phiếu yếu hoặc vi phạm xu hướng.

#### B. Kiểm Tra Biểu Đồ Đa Tầng 4 Lớp:
1. **Lớp 1 (Nến OHLC + VSA + VCP):** Các vòng cung VCP phải siết chặt biên độ; không có nến cảnh báo `Upthrust (UT)` hay `EVR - Phân phối ngầm (EVR-D)`.
2. **Lớp 2 (Mansfield RS):** Đường RS phải nằm trên đường 0 (tô màu xanh ngọc/xanh lá).
3. **Lớp 3 (Khối ngoại):** Cột mua ròng chiếm ưu thế.
4. **Lớp 4 (CVD & Cung Cầu):** Đường CVD tích lũy dốc lên đồng thuận với nhịp tăng giá.

> *<!-- Placeholder: Chèn ảnh chụp Thẻ Khuyến Nghị & Phiếu Lệnh Tổng Hợp Tab 1 tại đây -->*

---

### GIAI ĐOẠN 4: SOI NẾN VI MÔ & BẮT ĐIỂM VÀO LỆNH CHUẨN (TAB 10)
* **Vị trí trên giao diện:** **Tab 10: 🔍 Soi Nến Hằng Ngày (Bar-by-Bar)** (Module: [`src/candle_reader.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/candle_reader.py)).
* **Mục tiêu:** Bóc tách phiên giao dịch gần nhất dưới kính hiển vi để tránh mua phải phiên phân phối ngầm hoặc bẫy tăng ảo.

#### A. Bộ 4 Thẻ Đo Lường Vi Mô:
1. **Biến Động Giá & Vị Trí Đóng Cửa (`Close Position`):**
   $$\text{Close Position} = \frac{\text{Close} - \text{Low}}{\text{High} - \text{Low}} \times 100\%$$
   - *Chuẩn điểm mua:* $\text{Close Position} \ge 65\%$ (đóng cửa nửa trên, phe mua làm chủ phiên).
2. **Biên Độ Nến (`Spread Ratio` vs $MA20_{Spread}$):**
   - Với phiên bùng nổ vượt nền (SOS): Biên độ phải **Rộng đột biến ($> 1.3\times$)**.
   - Với phiên điều chỉnh rũ cung (LPS / No Supply): Biên độ phải **Nén siêu hẹp ($< 0.8\times$)**.
3. **Khối Lượng Giao Dịch (`Vol Ratio` vs $MA20_{Vol}$):**
   - Với nhịp điều chỉnh: Khối lượng bắt buộc phải **Cạn kiệt ($< 0.75\times$)** và thấp hơn phiên trước. Nếu nến giảm nhưng Vol cực đại ($> 1.8\times$) $\rightarrow$ Hủy lệnh mua ngay lập tức vì có lực xả hàng của tổ chức.
4. **Tỷ Lệ Râu Nến (Wick Analysis):**
   - Râu dưới dài ($> 35\%$ tổng biên độ): Thể hiện lực cầu bắt đáy rút chân mạnh mẽ.
   - Râu trên dài ($> 40\%$ tổng biên độ): Cảnh báo lực cung chặn bán từ phía trên, không nên mua đuổi.

#### B. Khung Callout Diễn Giải Hành Vi Cung Cầu Smart Money:
Đọc kỹ lời bình luận tự động để nắm bắt ý đồ của "tay to": Xác nhận nỗ lực đẩy giá đã mang lại kết quả tăng xứng đáng (Effort vs Result thuận chiều) hay xuất hiện tín hiệu bất thường.

> *<!-- Placeholder: Chèn ảnh chụp Bảng Giải Mã Cây Nến Tab 10 tại đây -->*

---

### GIAI ĐOẠN 5: TÍNH TOÁN QUY MÔ LỆNH & QUẢN TRỊ VỊ THẾ THỰC TẾ (TAB 1 & TAB 8)
* **Vị trí trên giao diện:** Công cụ Position Sizing (cuối Tab 1) & Sổ Lệnh Danh Mục (**Tab 8: 💼 Sổ Lệnh & Vị Thế Thực Tế**) (Module: [`src/risk_manager.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/risk_manager.py) & [`src/portfolio_tracker.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/portfolio_tracker.py)).

#### A. Công Thức Tính Quy Mô Lệnh Theo Lô Chẵn 100 CP:
$$\text{Số tiền rủi ro tối đa} = \text{Tổng Vốn (NAV)} \times \text{\% Rủi ro cho phép (Mặc định 1.5\%)}$$

$$\text{Khoảng cách cắt lỗ (VNĐ)} = \text{Giá Entry} - \text{Giá Stop Loss}$$

$$\text{Số lượng CP cần mua} = \left\lfloor \frac{\text{Số tiền rủi ro tối đa}}{\text{Khoảng cách cắt lỗ} \times 100} \right\rfloor \times 100$$

*(Đồng thời khống chế giá trị vị thế không vượt quá trần phân bổ tối đa 25% NAV để tránh bỏ trứng vào một giỏ).*

#### B. Kế Hoạch Hiện Thực Hóa Lợi Nhuận 4 Bước:
1. **Bước 1 (Vào lệnh):** Mua đúng số lượng cổ phiếu đã tính toán tại mức giá Entry.
2. **Bước 2 (Chốt lời TP1):** Khi giá tăng đạt **Tỷ lệ $R:R = 1:2.0$** (Lãi khoảng $+7\%$ đến $+8\%$):
   - **Bán chốt lời $50\%$ khối lượng** để khóa lợi nhuận vào túi.
   - **Nâng mức Stop Loss của $50\%$ khối lượng còn lại lên mức Giá Vốn (Break-even)** $\rightarrow$ Giao dịch trở thành *Free-Ride Trade* (Hoàn toàn không còn rủi ro thua lỗ).
3. **Bước 3 (Chốt lời TP2):** Khi giá tiếp tục tăng đạt **Tỷ lệ $R:R = 1:3.0$** (Lãi $+12\%$ đến $+18\%$):
   - Chốt lời toàn bộ phần vị thế còn lại hoặc tiếp tục nâng Trailing Stop theo đường MA20.
4. **Bước 4 (Cắt lỗ dứt khoát nếu sai):**
   - Nếu giá giảm chạm mức **Stop Loss** (thủng đáy cây nến LPS hoặc chạm ngưỡng $-5\%$ đến tối đa $-8\%$): **Bán cắt lỗ dứt khoát 100% vị thế**, bảo toàn vốn gốc cho các cơ hội tiếp theo.

#### C. Lưu Trữ & Giám Sát Tự Động Tại Tab 8:
- Ngay sau khi khớp lệnh thực tế, mở **Tab 8**, nhập thông tin và bấm **`➕ Thêm Vị Thế Vào Danh Mục`**.
- Dữ liệu được ghi bền vững vào file [`data/portfolio_positions.csv`](file:///d:/Antigravyti/Kiemcom_chungkhoan/data/portfolio_positions.csv).
- Mỗi ngày khi mở app, Tab 8 sẽ tự động so sánh giá thị trường hiện tại với Giá Vốn, tính % PnL và bật đèn thông báo:
  * 🎯 `CHẠM TP1 (Gợi ý chốt lời 50%)`
  * 🚀 `CHẠM TP2 (Chốt lời toàn bộ)`
  * 🚨 `CHẠM STOP LOSS (Cắt lỗ bảo vệ vốn)`

> *<!-- Placeholder: Chèn ảnh chụp Bảng Quản Trị Vị Thế Tab 8 tại đây -->*

---

## 4. BẢNG CHEAT-SHEET: 9 NHÃN NẾN VSA WYCKOFF & HÀNH ĐỘNG GIAO DỊCH

| Nhãn Nến | Tên Tín Hiệu Đầy Đủ | Dấu Hiệu Kỹ Thuật Định Lượng | Hành Động Tác Chiến |
| :---: | :--- | :--- | :--- |
| 🟢 **`LPS`** | **LPS (Sau SOS)**<br>*(Last Point of Support)* | Nhịp chỉnh 1–8 phiên sau nến nổ SOS; giá giữ trên 35% thân nến SOS, Vol cạn kiệt dốc xuống (`Vol Slope < 0` & $< 0.85\times MA20$) kèm nến Test Cung/No Supply. | **Điểm Mua Tốt Nhất:** Mở mua vị thế chính; SL đặt ngay dưới đáy nến SOS/LPS. |
| 🟢 **`SOS`** | **SOS / Breakout**<br>*(Sign of Strength)* | Nến tăng thân rộng ($> 1.3\times$), đóng cửa sát đỉnh ($\ge 75\%$), Volume bùng nổ ($\ge 1.5\times MA20$). | **Mua Bứt Phá:** Giải ngân khi giá vượt qua đường Pivot VCP, hoặc lưu vào Watchlist chờ nhịp LPS kế tiếp. |
| 🔵 **`TEST`** | **Test Cung**<br>*(Test for Supply)* | Giá nhúng sâu trong phiên rồi rút chân đóng cửa nửa trên ($\ge 45\%$), thanh khoản cạn kiệt ($< 0.75\times MA20$). | **Mua Thăm Dò:** Thường là phiên rũ hàng cuối cùng ngay trước phiên nổ giá SOS. |
| 🔵 **`NS`** | **No Supply**<br>*(Nến Cạn Cung)* | Nến điều chỉnh thân hẹp ($\le 0.8\times$), Vol cạn kiệt ($< 0.75\times MA20$) và thấp hơn phiên trước. | **Tín Hiệu Gom Hàng Tốt:** Áp lực bán đã kiệt quệ, chuẩn bị sẵn sàng mở lệnh mua. |
| 🟠 **`ND`** | **No Demand**<br>*(Tăng Thiếu Cầu)* | Nến tăng hoặc giữ giá, biên độ hẹp ($< 0.85\times$), Vol cạn kiệt dưới MA20 Vol, không có rút chân test cung. | **Cảnh Báo Hồi Phục Ảo:** Smart Money không mặn mà mua lên; tuyệt đối không mua đuổi. |
| 🟡 **`SV`** | **Stopping Volume**<br>*(Khối Lượng Dừng Giảm)* | Nến giảm sau nhịp rơi dài nhưng Vol cực đại ($> 1.8\times MA20$) kèm rút chân mạnh ($\ge 40\%$). | **Quan Sát Vùng Đáy:** Dòng tiền tổ chức bắt đầu đỡ giá hấp thụ bán tháo; chờ thêm nến Test Cung để mua. |
| 🔴 **`UT`** | **Upthrust / Climax**<br>*(Bẫy Tăng Giá)* | Vượt đỉnh trong phiên nhưng bị bán dội ngược đóng cửa sát đáy ($< 35\%$) kèm Vol lớn ($\ge 1.5\times MA20$). | **Cảnh Báo Rủi Ro Cao:** Bẫy tăng giá xả hàng; chủ động chốt lời hoặc hạ tỷ trọng ngay. |
| 🔴 **`EVR-D`** | **EVR - Phân Phối Ngầm**<br>*(Effort vs Result Dumping)* | Volume rất lớn ($\ge 1.5\times MA20$) nhưng thân nến hẹp ($\le 0.8\times$), xuất hiện ở vùng đỉnh 60 phiên hoặc xa MA50 ($> 15\%$). | **Cảnh Báo Xả Ngầm:** Nỗ lực đẩy giá lớn bị lực cung chặn bán áp đảo; không mua mới, canh bán bảo toàn lãi. |
| 🔵 **`EVR-A`** | **EVR - Hấp Thụ Cung**<br>*(Effort vs Result Absorption)* | Volume rất lớn ($\ge 1.5\times MA20$) nhưng thân nến hẹp ($\le 0.8\times$), xuất hiện ở vùng nền tích lũy hoặc sát MA20/MA50. | **Tín Hiệu Gom Hàng:** Smart Money hấp thụ sạch lượng cung trôi nổi; canh mua khi xuất hiện Test Cung sau đó. |

---

## 5. BẢNG CHECKLIST 1 PHÚT TRƯỚC KHI ĐẶT LỆNH (PRE-FLIGHT CHECKLIST)

In hoặc lưu bảng kiểm này để kiểm tra nhanh trước khi bấm nút Enter trên phần mềm giao dịch:

- [ ] **1. Môi trường thị trường:** VN-Index đang ở **Đèn Xanh** hoặc **Đèn Vàng** ($\le 3$ ngày phân phối)?
- [ ] **2. Nhóm ngành dẫn dắt:** Ngành của cổ phiếu nằm trong pha **Leading** hoặc **Improving** trên Tab 9 RRG?
- [ ] **3. Kênh xu hướng dài hạn:** Giá cổ phiếu nằm trên cả hai đường **MA100 & MA200** trên Tab 7?
- [ ] **4. Sức mạnh tương đối:** Đường **Mansfield RS > 0** (màu xanh trên Tab 1 & Tab 2)?
- [ ] **5. Tín hiệu VSA:** Xuất hiện điểm mua chuẩn **`LPS`**, **`Test Cung`**, **`No Supply`** hoặc **`VCP Breakout`**?
- [ ] **6. Thanh khoản rũ:** Khối lượng điều chỉnh dốc xuống (`Vol Slope < 0`) và cạn kiệt trên Tab 10?
- [ ] **7. Điểm Confluence:** Điểm hội tụ **Confluence Score $\ge 75$ điểm** (Khuyến nghị Mua Mạnh)?
- [ ] **8. Quy mô lệnh (Position Sizing):** Đã tính đúng khối lượng lô 100 theo mức rủi ro **$\le 1.5\%$ NAV**?
- [ ] **9. Mức cắt lỗ:** Ngưỡng Stop Loss không vượt quá **$-8\%$** và đặt ngay dưới đáy nến hỗ trợ?
- [ ] **10. Kế hoạch chốt lời:** Đã xác định rõ mức giá chốt $50\%$ tại **TP1 (Tỷ lệ 1:2)**?

---

## 6. NHẬT KÝ NÂNG CẤP & LỘ TRÌNH PHÁT TRIỂN TƯƠNG LAI

### Lịch Sử Phiên Bản (Changelog):
- **v1.0 (08/11/2026):** Hoàn thiện 10 Tab nghiệp vụ, tích hợp Module Đọc Nến Hằng Ngày `Bar-by-Bar` (Tab 10), Bản Đồ Xoay Vòng Dòng Tiền Ngành RRG (Tab 9), Sổ Lệnh Danh Mục (Tab 8), Báo Cáo Sức Khỏe Thị Trường VN-Index và Phiếu Lệnh Tổng Hợp Confluence Score.

### Các Tính Năng Dự Kiến Nâng Cấp Kế Tiếp:
1. **Chụp & Tích Hợp Ảnh Minh Họa Thực Tế:**
   - Bổ sung thư mục `docs/images/` chứa các ảnh chụp màn hình thực tế của từng Tab giao diện vào các vị trí đánh dấu `<!-- Placeholder -->`.
2. **Cảnh Báo Realtime & Tích Hợp Webhook / Telegram Bot:**
   - Bắn thông báo tức thời qua Telegram khi cổ phiếu trong Watchlist xuất hiện tín hiệu `LPS` hoặc chạm ngưỡng `TP1` / `Stop Loss`.
3. **Mô Phỏng Monte Carlo & Machine Learning Ranking:**
   - Bổ sung thuật toán xếp hạng học máy (LightGBM/XGBoost) kết hợp kiểm định chuỗi phân phối ngẫu nhiên Monte Carlo cho động cơ Backtest ở Tab 6.
4. **Nhật Ký Tâm Lý Giao Dịch (Trading Psychology Diary):**
   - Mở rộng Tab 8 để người dùng ghi chú cảm xúc, lý do vi phạm kỷ luật (nếu có) sau mỗi lệnh đóng để hoàn thiện tư duy giao dịch theo thời gian.

---
*Tài liệu nội bộ thuộc dự án **Kiemcom_chungkhoan**. Biên soạn và chuẩn hóa bởi Senior Quantitative Trading & Fintech Software Architect.*

