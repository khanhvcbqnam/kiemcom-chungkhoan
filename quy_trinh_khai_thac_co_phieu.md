# 📖 QUY TRÌNH KHAI THÁC & GIAO DỊCH CỔ PHIẾU ĐỊNH LƯỢNG (SOP)
## DỰ ÁN HỆ THỐNG GIAO DỊCH VSA - VCP - WYCKOFF "KIEMCOM_CHUNGKHOAN"

> **Phiên bản tài liệu:** 2.0 (Kiến Trúc Hành Trình Giao Dịch Tuần Tự 5 Bước SOP Chuẩn)  
> **Cập nhật lần cuối:** 11/11/2026  
> **Động cơ phân tích:** Dữ liệu EOD 1.546 mã FireAnt MetaKit (Giá, Khối ngoại, Cung cầu Orderflow)  
> **Triết lý cốt lõi:** Phương pháp Top-Down Quantitative Wyckoff & Minervini (Thị Trường Chung $\rightarrow$ Nhóm Ngành $\rightarrow$ Cổ Phiếu $\rightarrow$ Nến Vi Mô & AI $\rightarrow$ Quản Trị Rủi Ro $\rightarrow$ Sổ Lệnh Thực Chiến)

---

## MỤC LỤC
1. [Sơ Đồ Dòng Chảy Tác Chiến (5-Step Quantitative Flowchart)](#1-sơ-đồ-dòng-chảy-tác-chiến-5-step-quantitative-flowchart)
2. [Lịch Trình Thực Thi Hằng Ngày (Daily Execution Routine)](#2-lịch-trình-thực-thi-hằng-ngày-daily-execution-routine)
3. [Chi Tiết Quy Trình 5 Bước SOP Khai Thác Cổ Phiếu](#3-chi-tiết-quy-trình-5-bước-sop-khai-thác-cổ-phiếu)
   - [BƯỚC 1: Thị Trường & Ngành (Market & Sector Macro)](#bước-1-thị-trường--ngành-market--sector-macro)
   - [BƯỚC 2: Tầm Soát Dẫn Sóng (Screening & Leadership)](#bước-2-tầm-soát-dẫn-sóng-screening--leadership)
   - [BƯỚC 3: Phân Tích Đa Tầng & AI (Deep-Dive & AI Multi-Agent)](#bước-3-phân-tích-đa-tầng--ai-deep-dive--ai-multi-agent)
   - [BƯỚC 4: Đi Tiền & Rủi Ro (Position Sizing & Risk Management)](#bước-4-đi-tiền--rủi-ro-position-sizing--risk-management)
   - [BƯỚC 5: Sổ Lệnh Thực Chiến (Portfolio Tracking & Watchlist)](#bước-5-sổ-lệnh-thực-chiến-portfolio-tracking--watchlist)
4. [Bảng Cheat-Sheet: 9 Nhãn Nến VSA Wyckoff & Hành Động Giao Dịch](#4-bảng-cheat-sheet-9-nhãn-nến-vsa-wyckoff--hành-động-giao-dịch)
5. [Bảng Checklist 1 Phút Trước Khi Đặt Lệnh (Pre-Flight Checklist)](#5-bảng-checklist-1-phút-trước-khi-đặt-lệnh-pre-flight-checklist)
6. [Nhật Ký Nâng Cấp & Lộ Trình Phát Triển Tương Lai](#6-nhật-ký-nâng-cấp--lộ-trình-phát-triển-tương-lai)

---

## 1. SƠ ĐỒ DÒNG CHẢY TÁC CHIẾN (5-STEP QUANTITATIVE FLOWCHART)

```mermaid
flowchart TD
    Start(["⏰ 15:15 Hằng ngày: Cập nhật dữ liệu FireAnt EOD"]) --> Step1
    
    subgraph B1 ["🚦 BƯỚC 1: THỊ TRƯỜNG & NGÀNH"]
        Step1["1. Đèn Tín Hiệu & Ngày Phân Phối VN-Index"]
        Step1 --> CheckRegime{"Đèn màu gì?"}
        CheckRegime -- "🔴 ĐÈN ĐỎ (≥ 5 Ngày PP)" --> ActionRed["🚨 DỪNG MUA MỚI<br>Phòng thủ tiền mặt / Quản trị vị thế mở"]
        CheckRegime -- "🟡 ĐÈN VÀNG (3 - 4 Ngày PP)" --> ActionYellow["⚠️ Thăm dò tỷ trọng nhỏ (30 - 50% NAV)<br>Ưu tiên nền VCP chặt"]
        CheckRegime -- "🟢 ĐÈN XANH (0 - 2 Ngày PP)" --> ActionGreen["✅ MÔI TRƯỜNG AN TOÀN<br>Mở mua 80 - 100% tỷ trọng"]
        ActionGreen --> Step1_RRG["2. Ma Trận RRG & 13 Nhóm Ngành"]
        ActionYellow --> Step1_RRG
        Step1_RRG --> PickTopSector["Lọc Ngành ở pha: 🟢 Leading & 🔵 Improving<br>Bấm chọn ngành dẫn đầu ➔ Xem Top cổ phiếu có RS cao nhất"]
    end

    PickTopSector --> Step2

    subgraph B2 ["🎯 BƯỚC 2: TẦM SOÁT DẪN SÓNG (5 PHỄU LỌC TINH HOA)"]
        Step2["1. 🛡️ Cổ Phiếu Đề Kháng & Radar T+5 (Tỷ lệ giữ nhịp ≥ 75%, Higher Low)"]
        Step2 --> Step2_1["2. 🔍 Quét Tín Hiệu VSA - VCP (LPS sau SOS, Test Cung, No Supply)"]
        Step2_1 --> Step2_2["3. 🚀 Siêu Cổ Phiếu Tạo Đáy Trước VN-Index (≥ 1 đến ≥ 3 phiên)"]
        Step2_2 --> Step2_3["4. 🌊 Nước Ngoài Mua Ròng & Cầu Chủ Động Tuần (CVD > 0)"]
        Step2_3 --> Step2_4["5. 📈 Kênh Xu Hướng Trung - Dài Hạn (Close > MA100 & MA200)"]
    end

    Step2_4 --> Step3

    subgraph B3 ["🔬 BƯỚC 3: PHÂN TÍCH ĐA TẦNG & AI"]
        Step3["1. 📊 Biểu Đồ 4 Tầng D1 & Thẩm Định Confluence Score"]
        Step3 --> ConfluenceCheck{"Confluence Score?"}
        ConfluenceCheck -- "< 60 điểm" --> RejectStock["❌ Loại bỏ / Cho vào Watchlist theo dõi thêm"]
        ConfluenceCheck -- "60 - 74 điểm" --> BuySmall["🟡 MUA THĂM DÒ (30 - 50% vị thế)"]
        ConfluenceCheck -- "≥ 75 điểm" --> BuyStrong["🔥 MUA MẠNH (Đạt chuẩn 5 yếu tố)"]
        BuyStrong --> W1_Check["2. ⏱️ Đa Khung Thời Gian W1 vs D1 (W1 Uptrend & Mansfield RS > 0)"]
        BuySmall --> W1_Check
        W1_Check --> BarByBar["3. 🔍 Soi Nến Bar-by-Bar & AI Wyckoff Multi-Agent (4 Agent + Playbook)"]
    end

    BarByBar --> Step4

    subgraph B4 ["🛡️ BƯỚC 4: ĐI TIỀN & RỦI RO"]
        Step4["1. 🧮 Định Cỡ Vị Thế (Lô 100 theo Rủi Ro ≤ 1.5% NAV, Max 25% NAV)"]
        Step4 --> PlanSteps["2. 📋 Kế Hoạch 4 Bước: Entry ➔ TP1 (1:2) ➔ TP2 (1:3) ➔ Stop Loss (≤ -8%)"]
        PlanSteps --> BacktestProb["3. 🎯 Backtest Xác Suất Thắng Lịch Sử (T+5, T+10, T+20, Realized R:R)"]
    end

    BacktestProb --> Step5

    subgraph B5 ["💼 BƯỚC 5: SỔ LỆNH THỰC CHIẾN"]
        Step5["1. 💼 Nhập Vị Thế Vào Sổ Lệnh (data/portfolio_positions.csv)"]
        Step5 --> MonitorTrade["2. 🔔 Tự Động Bám Sát Lãi/Lỗ & Bật Đèn Cảnh Báo:<br>🎯 Chạm TP1 (Bán 50%) | 🚀 Chạm TP2 (Bán hết) | 🚨 Chạm SL (Cắt lỗ)"]
        MonitorTrade --> WatchlistSync["3. ⭐ Quản Lý Danh Mục Theo Dõi Nhanh (Watchlist)"]
    end
```
```

---

## 2. LỊCH TRÌNH THỰC THI HẰNG NGÀY (DAILY EXECUTION ROUTINE)

| Khung Giờ | Giai Đoạn Tác Chiến | Thao Tác Cụ Thể Trên Ứng Dụng | Mục Tiêu Đầu Ra |
| :--- | :--- | :--- | :--- |
| **15:15 – 15:45**<br>*(Sau giờ đóng cửa)* | **BƯỚC 1: Thị Trường & Ngành**<br>➔ **BƯỚC 2: Tầm Soát Dẫn Sóng** | 1. Đọc đèn giao thông VN-Index & Phân bổ NAV.<br>2. Xem RRG tìm ngành Leading/Improving.<br>3. Quét 5 phễu lọc: Đề kháng & Radar T+5, VSA-VCP, Tạo đáy trước VNI, Khối ngoại & CVD, MA100/200. | Lập danh sách ngắn (Shortlist) gồm **3 – 5 mã tiềm năng nhất**. |
| **15:45 – 16:30**<br>*(Phân tích chuyên sâu)* | **BƯỚC 3: Phân Tích Đa Tầng & AI**<br>➔ **BƯỚC 4: Đi Tiền & Rủi Ro** | 1. Soi biểu đồ 4 tầng D1, đa khung W1 & Confluence Score ($\ge 75$đ).<br>2. Soi Bar-by-bar và chạy AI Wyckoff Multi-Agent + Playbook.<br>3. Nhập NAV vào công cụ Position Sizing (rủi ro $\le 1.5\%$).<br>4. Kiểm chứng xác suất tại tab Backtest. | Xác định trước: **Giá Entry, Giá SL, Giá TP và Số lượng CP cần mua**. |
| **08:45 – 09:00**<br>*(Trước phiên ATO hôm sau)* | **Rà Soát Pre-Market & Đặt Lệnh** | 1. Đối chiếu tin tức vĩ mô / diễn biến chứng khoán thế giới.<br>2. Cài sẵn lệnh điều kiện (Stop-Limit / OCO nếu có) trên app chứng khoán. | Tâm thế chủ động, không bị cuốn vào bảng điện nhảy giá. |
| **09:00 – 14:30**<br>*(Trong phiên giao dịch)* | **BƯỚC 5: Sổ Lệnh Thực Chiến** | 1. Khi lệnh khớp, vào **Bước 5** nhấn `➕ Thêm Vị Thế` để lưu vào sổ lệnh.<br>2. Quan sát cảnh báo tự động chạm TP1 / TP2 / SL. | Kỷ luật tuân thủ ngưỡng cắt lỗ và chốt lời tự động. |

---

## 3. CHI TIẾT QUY TRÌNH HÀNH TRÌNH GIAO DỊCH TUẦN TỰ 5 BƯỚC (5-STEP SOP WORKFLOW)

### 🚦 BƯỚC 1: THỊ TRƯỜNG & NGÀNH (MARKET & SECTOR MACRO)
* **Vị trí trên giao diện:** **Bước 1: 🚦 Thị Trường & Ngành**
  - Sub-tab 1: **🚦 Trạng Thái VN-Index & Phân Bổ NAV**
  - Sub-tab 2: **🗺️ Xoay Vòng Dòng Tiền 13 Nhóm Ngành (RRG)**
* **Mục tiêu:** Xác định bối cảnh vĩ mô dòng tiền (Market Regime) và định vị các nhóm ngành đang hút tiền mạnh nhất (Leading / Improving) trước khi chọn cổ phiếu.

#### A. Trạng Thái Thị Trường & Đèn Giao Thông VN-Index:
* **Cơ chế định lượng:**
  - Hệ thống tự động quét 25 phiên giao dịch gần nhất của `VNINDEX`.
  - Một phiên được tính là **Ngày Phân Phối (Distribution Day)** khi:
    $$\Delta \text{Close} \le -0.2\% \quad \text{và} \quad \text{Volume} > \text{Volume}_{t-1}$$
  - Ngày phân phối tự động bị xóa bỏ sau 25 phiên hoặc khi chỉ số bứt phá vượt đỉnh gần nhất $+5\%$.
* **Chiến lược phân bổ tỷ trọng tài sản (Asset Allocation):**
  - 🟢 **ĐÈN XANH (0 – 2 ngày phân phối):** Xu hướng Uptrend được xác nhận. Tỷ lệ phân bổ: **80% - 100% Cổ phiếu / 0% Tiền mặt**.
  - 🟡 **ĐÈN VÀNG (3 – 4 ngày phân phối):** Thị trường bắt đầu có áp lực chốt lời, phân hóa mạnh. Tỷ lệ phân bổ: **50% Cổ phiếu / 50% Tiền mặt**.
  - 🔴 **ĐÈN ĐỎ ($\ge 5$ ngày phân phối):** Phân phối diện rộng, rủi ro điều chỉnh sâu cận kề. Tỷ lệ phân bổ: **0% - 20% Cổ phiếu / 80% - 100% Tiền mặt**. Tuyệt đối không mở vị thế mới!

#### B. Định Vị Dòng Tiền Ngành, Ma Trận RRG & Top Siêu Cổ Phiếu Dẫn Đầu:
* **Nguyên lý RRG (Relative Rotation Graph):**
  - **Trục hoành ($X$):** $RS\text{-Ratio} = \text{Tỷ số sức mạnh của nhóm ngành so với VN-Index}$ (Chu kỳ 50 phiên).
  - **Trục tung ($Y$):** $RS\text{-Momentum} = \text{Đà tăng tốc của sức mạnh tương đối trong 5 phiên gần nhất}$.
* **Quy tắc chọn nhóm ngành:**
  1. 🟢 **Nhóm Dẫn Dắt (Leading):** $RS\text{-Ratio} > 0$ và $RS\text{-Momentum} > 0$. Đây là các ngành hút tiền mạnh nhất, giá cổ phiếu bứt phá mạnh hơn thị trường chung. **$\rightarrow$ Ưu tiên giải ngân 70% danh mục.**
  2. 🔵 **Nhóm Cải Thiện (Improving):** $RS\text{-Ratio} \le 0$ nhưng $RS\text{-Momentum} > 0$. Dòng tiền thông minh bắt đầu đổ vào sau nhịp tạo đáy dài hạn. **$\rightarrow$ Canh gom sớm tại nền tích lũy.**
  3. 🟡 **Nhóm Suy Yếu (Weakening):** Đã qua giai đoạn tăng nóng, đà tăng chậm lại. **$\rightarrow$ Canh chốt lời từng phần, không mua mới.**
  4. 🔴 **Nhóm Tụt Hậu (Lagging):** Dòng tiền tháo chạy, yếu hơn thị trường chung. **$\rightarrow$ Tuyệt đối tránh xa, không bắt đáy.**
* **Bảng Siêu Cổ Phiếu Dẫn Đầu Các Ngành Mạnh (Leaders Across Sectors):**
  - Tự động quét và tổng hợp Top các cổ phiếu có **Mansfield RS cao nhất** từ các ngành Leading & Improving (lọc thanh khoản $\ge 150.000$ CP/phiên), xếp hạng từ mạnh nhất đến yếu nhất.
  - Cung cấp hàng **Button Chips** chọn nhanh (`[🔍 Soi DPG]`, `[🔍 Soi CTD]`, `[🔍 Soi VCG]`...).
* **Khu vực Tầm Soát & Trích Xuất Fact Sheet Nhanh:**
  - Hiển thị ngay 4 thẻ metric tốc hành: Sức mạnh RS & xếp hạng trong ngành, Hành động VSA (3P), Trạng thái kháng thị trường (Higher Low), và Dòng tiền Orderflow $\Delta V$ + Khối ngoại.
  - Nút **`🚀 Chuyển Thẳng Sang BƯỚC 3`** (Soi Biểu Đồ Đa Tầng & AI) và nút **`⭐ Thêm Vào Radar Thử Lửa (BƯỚC 2)`**.

---

### 🎯 BƯỚC 2: TẦM SOÁT DẪN SÓNG (SCREENING & LEADERSHIP - 5 BỘ LỌC TINH HOA)
* **Vị trí trên giao diện:** **Bước 2: 🎯 Tầm Soát Dẫn Sóng**
  - Sub-tab 1: **🛡️ Đề Kháng & Radar T+5** (Module: [`src/resilient_scanner.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/resilient_scanner.py))
  - Sub-tab 2: **🎯 Quét Tín Hiệu VSA - VCP** (Module: [`src/vsa_vcp_screener.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/vsa_vcp_screener.py))
  - Sub-tab 3: **🏆 Cổ Phiếu Tạo Đáy Trước VN-Index**
  - Sub-tab 4: **🌊 Khối Ngoại Mua Ròng & Cầu Chủ Động Tuần (CVD)**
  - Sub-tab 5: **📈 Cổ Phiếu Nằm Trên MA100 & MA200**
* **Mục tiêu:** Tầm soát từ 1.546 mã nhị phân EOD, chọn ra các viên ngọc quý bằng 5 phễu lọc chuyên biệt:

1. **Bộ Lọc 1 (🛡️ Đề Kháng & Radar T+5):**
   - Lọc các cổ phiếu giữ nền vững chắc, không giảm hoặc bật tăng xanh khi VN-Index đỏ lửa.
   - Cơ chế Radar động: Tự động khóa mốc $T+0$ tại ngày quan sát (`as_of_date`), theo dõi $T+1 \to T+5$ kiểm chứng phân hóa:
     * 🚀 `BỨT PHÁ DẪN SÓNG`: Tăng $\ge +5\%$ hoặc nổ nến SOS (Vol $\ge 1.4\times$, Close Pos $\ge 70\%$).
     * ❌ `BÁN BÙ / LOẠI BỎ`: Thủng hỗ trợ đáy gần nhất hoặc gãy MA20 kèm Vol $\ge 1.2\times$.
     * ⏳ `ĐANG THỬ LỬA`: Tiếp tục giữ vững nền giá an toàn.
2. **Bộ Lọc 2 (🎯 Quét Tín Hiệu VSA - VCP):**
   - Quét tín hiệu nổ chuẩn:
     * 🟢 **`LPS (Sau SOS)`**: Điểm tựa mua đẹp nhất, xuất hiện sau cây nến bùng nổ SOS, khối lượng nhịp chỉnh cạn kiệt (`Vol Slope < 0`).
     * 🔵 **`Test Cung` / `No Supply`**: Phiên kiểm tra cung cuối cùng tại nền giá trước khi bứt phá.
     * 🔵 **`EVR-A`**: Nỗ lực hấp thụ nguồn cung trôi nổi tại hỗ trợ.
3. **Bộ Lọc 3 (🏆 Cổ Phiếu Tạo Đáy Trước VN-Index):**
   - Dò tìm các "siêu cổ phiếu" có dấu ấn Smart Money đỡ giá: Cổ phiếu ngừng rơi và tạo đáy trước VN-Index $\ge 3$ phiên, bật tăng trở lại trong khi VN-Index vẫn còn đang giảm điểm (`holds_bottom = True`).
4. **Bộ Lọc 4 (🌊 Khối Ngoại Mua Ròng & Cầu Chủ Động Tuần - CVD):**
   - Lọc các cổ phiếu có Khối ngoại mua ròng dương mạnh trong 5 phiên gần nhất.
   - Kiểm tra **Volume Delta tích lũy (CVD)** dương: Lực đặt mua chủ động áp đảo lực đặt bán chủ động.
5. **Bộ Lọc 5 (📈 Cổ Phiếu Trên MA100 & MA200):**
   - Đảm bảo cổ phiếu nằm trong chu kỳ tăng trưởng trung - dài hạn (Stage 2 Uptrend của Stan Weinstein & Mark Minervini).
   - Điều kiện bắt buộc: $\text{Close} > MA100$ và $\text{Close} > MA200$.

---

### 🔬 BƯỚC 3: PHÂN TÍCH ĐA TẦNG & AI (DEEP-DIVE & AI MULTI-AGENT)
* **Vị trí trên giao diện:** **Bước 3: 🔬 Phân Tích Đa Tầng & AI**
  - Sub-tab 1: **📊 Biểu Đồ 4 Tầng D1 & Điểm Confluence**
  - Sub-tab 2: **⏱️ Đa Khung Thời Gian W1 vs D1**
  - Sub-tab 3: **🔍 Soi Nến Bar-by-Bar & AI Wyckoff Multi-Agent + Playbook**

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

#### B. Kiểm Tra Biểu Đồ Đa Tầng 4 Lớp & Đa Khung W1 vs D1:
1. **Lớp 1 (Nến OHLC + VSA + VCP):** Các vòng cung VCP phải siết chặt biên độ; không có nến cảnh báo `Upthrust (UT)` hay `EVR - Phân phối ngầm (EVR-D)`.
2. **Lớp 2 (Mansfield RS):** Đường RS phải nằm trên đường 0 (tô màu xanh ngọc/xanh lá).
3. **Lớp 3 (Khối ngoại):** Cột mua ròng chiếm ưu thế.
4. **Lớp 4 (CVD & Cung Cầu):** Đường CVD tích lũy dốc lên đồng thuận với nhịp tăng giá.
5. **Đa khung W1 vs D1:** Xu hướng Tuần (W1) làm kim chỉ nam bảo vệ lưng, điểm vào chi tiết thực thi tại Ngày (D1).

#### C. Soi Nến Bar-by-Bar & Hội Đồng AI Wyckoff Multi-Agent + Playbook Tự Động:
- **Bộ 4 Thẻ Vi Mô:** Vị trí đóng cửa (`Close Position`), Biên độ nến (`Spread Ratio`), Khối lượng nến (`Vol Ratio`), Tỷ lệ râu nến (Wick Analysis).
- **Bảng Nhật Ký Chi Tiết 30 Phiên (Fact Sheet chuẩn Excel):** Bóc tách đầy đủ 18 trường định lượng vi mô nến, dòng tiền khối ngoại ròng, CVD Volume Delta và diễn giải hành vi Smart Money từng phiên.
- **Hội đồng AI Multi-Agent & Vòng lặp Tri thức Kế thừa (Auto-Auditing Loop):**
  * 🟢 **Agent 1 (Quant Diagnostician):** Trích xuất Fact Sheet thuần số học 100% khách quan.
  * 🟡 **Agent 2 & 3 (Wyckoff Strategist & Devil's Advocate):** Phân tích 2 góc nhìn đối lập:
    - *Thuận cung cầu:* Xác nhận điểm nổ Vol và nhịp rũ cạn cung.
    - *Phản biện rủi ro (Devil's Advocate):* Bóc tách Volume Delta 2 phiên gần nhất so với phiên tăng trước (cảnh báo bán chốt lời ngắn hạn khi CVD âm $\ge 50\%$); đối chiếu trực tiếp với các ca mẫu thành công và bẫy giá thất bại trong Playbook (`CASE_POST_SOS_DISTRIBUTION_TRAP`).
  * ⚖️ **Agent 4 (Executive Reporter):** 
    - Phân tách rạch ròi: `MUA BỨT PHÁ (SOS)` (nếu nổ tại phiên mới nhất) vs `CHỜ NHỊP KIỂM ĐỊNH (LPS SAU SOS)` (nếu SOS xuất hiện 1-3 phiên trước và đang điều chỉnh thoái lui).
    - Tự động tối ưu hóa Buy Zone lùi về sát trục MA20 / 50% thân nến SOS để đảm bảo tỷ lệ R:R theo TP1 luôn $\ge 1.5 : 1$.
    - Tự động kích hoạt ghi nhớ ngầm vào `data/pending_evaluations.json` để kiểm chứng sau T+10..T+20 phiên.
  * 🧠 **Bộ Não Playbook Kế Thừa (Auto Playbook Auditor):** Tự động kiểm chứng và cập nhật vào `src/knowledge_base/playbook_cases.json`, duy trì tối đa 5 ca thành công và 3 ca bẫy giá điển hình nhất.

---

### 🛡️ BƯỚC 4: ĐI TIỀN & RỦI RO (POSITION SIZING & RISK MANAGEMENT)
* **Vị trí trên giao diện:** **Bước 4: 🛡️ Đi Tiền & Rủi Ro**
  - Sub-tab 1: **🧮 Định Cỡ Vị Thế & Kế Hoạch 4 Bước**
  - Sub-tab 2: **🎯 Kiểm Thử & Xác Suất Lịch Sử (Backtest)**
* **Mục tiêu:** Tính toán số lượng cổ phiếu cần mua chính xác theo chuẩn lô chẵn 100 CP dựa trên rủi ro cho phép $\le 1.5\%$ NAV và kiểm chứng xác suất thắng.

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

#### C. Thẩm Định Xác Suất Lịch Sử (Backtest Engine):
- Kiểm thử xác suất thắng (`Win Rate %`), tỷ lệ chạm `TP1 (+7%)`, `TP2 (+15%)`, dính `SL (-5%)` và tỷ lệ `Realized R:R` thực tế tại các mốc nắm giữ $T+5, T+10, T+20$.

---

### 💼 BƯỚC 5: SỔ LỆNH THỰC CHIẾN (PORTFOLIO TRACKING & WATCHLIST)
* **Vị trí trên giao diện:** **Bước 5: 💼 Sổ Lệnh Thực Chiến**
  - Sub-tab 1: **💼 Sổ Lệnh & Vị Thế Thực Tế** (Module: [`src/portfolio_tracker.py`](file:///d:/Antigravyti/Kiemcom_chungkhoan/src/portfolio_tracker.py))
  - Sub-tab 2: **⭐ Quản Lý Danh Mục Theo Dõi (Watchlist Manager)**
* **Mục tiêu:** Giám sát danh mục đầu tư thực tế hàng ngày, tự động kích hoạt cảnh báo TP/SL và quản lý các danh sách cổ phiếu theo dõi linh hoạt.

#### A. Giám Sát Tự Động Sổ Lệnh Thực Tế:
- Ngay sau khi khớp lệnh thực tế, mở **Bước 5**, nhập thông tin và bấm **`➕ Thêm Vị Thế Vào Danh Mục`**.
- Dữ liệu được ghi bền vững vào file [`data/portfolio_positions.csv`](file:///d:/Antigravyti/Kiemcom_chungkhoan/data/portfolio_positions.csv).
- Mỗi ngày khi mở app, Bước 5 sẽ tự động so sánh giá thị trường hiện tại với Giá Vốn, tính % PnL và bật đèn thông báo:
  * 🎯 `CHẠM TP1 (Gợi ý chốt lời 50%)`
  * 🚀 `CHẠM TP2 (Chốt lời toàn bộ)`
  * 🚨 `CHẠM STOP LOSS (Cắt lỗ bảo vệ vốn)`

#### B. Quản Lý Watchlist:
- Gom nhóm các cổ phiếu tiềm năng theo từng chủ đề hoặc đợt sóng thị trường.
- Tra cứu nhanh và xuất dữ liệu báo cáo khi cần.

---

## 4. BẢNG CHEAT-SHEET: 12 NHÃN NẾN VSA WYCKOFF & HÀNH ĐỘNG GIAO DỊCH

| Nhãn Nến | Tên Tín Hiệu Đầy Đủ | Dấu Hiệu Kỹ Thuật Định Lượng | Hành Động Tác Chiến |
| :---: | :--- | :--- | :--- |
| 🟢 **`LPS`** | **LPS (Sau SOS)**<br>*(Last Point of Support)* | Nhịp chỉnh 1–8 phiên sau nến nổ SOS; giá giữ trên 35% thân nến SOS, Vol cạn kiệt dốc xuống (`Vol Slope < 0` & $< 0.85\times MA20$) kèm nến Test Cung/No Supply. | **Điểm Mua Tốt Nhất:** Mở mua vị thế chính; SL đặt ngay dưới đáy nến SOS/LPS. |
| 🟢 **`SOS`** | **SOS / Breakout**<br>*(Sign of Strength)* | Nến tăng thân rộng ($> 1.3\times$), đóng cửa sát đỉnh ($\ge 75\%$), Volume bùng nổ ($\ge 1.5\times MA20$). | **Mua Bứt Phá:** Giải ngân khi giá vượt qua đường Pivot VCP, hoặc lưu vào Watchlist chờ nhịp LPS kế tiếp. |
| 🟣 **`SPRING`** | **Spring (Rũ bỏ đáy)**<br>*(Wyckoff Spring)* | Giá nhúng thủng hỗ trợ đáy 10 phiên trước nhưng rút chân mạnh mẽ đóng cửa trở lại trên đáy cũ ($Close\_pos \ge 50\%$). | **Điểm Mua Gom Rũ Bỏ:** Rũ cung kinh điển của Smart Money; mở vị thế thăm dò kèm Stop Loss chặt ngay dưới râu nến Spring. |
| 🔵 **`TEST-SP`** | **Test Spring (Kiểm định)**<br>*(Test of Spring)* | Xuất hiện 1-3 phiên sau cây nến Spring, giá retest vùng đáy Spring với biên độ hẹp ($\le 0.85\times$) và Vol cạn kiệt ($\le 0.70\times MA20$). | **Điểm Mua R:R Tối Ưu:** Xác nhận cạn kiệt cung trôi nổi; mở vị thế gia tăng tỷ trọng an toàn. |
| 🔵 **`TEST`** | **Test Cung**<br>*(Test for Supply)* | Giá nhúng sâu trong phiên rồi rút chân đóng cửa nửa trên ($\ge 45\%$), thanh khoản cạn kiệt ($< 0.75\times MA20$). | **Mua Thăm Dò:** Thường là phiên rũ hàng cuối cùng ngay trước phiên nổ giá SOS. |
| 🔵 **`NS`** | **No Supply**<br>*(Nến Cạn Cung)* | Nến điều chỉnh thân hẹp ($\le 0.8\times$), Vol cạn kiệt ($< 0.75\times MA20$) và thấp hơn phiên trước. | **Tín Hiệu Gom Hàng Tốt:** Áp lực bán đã kiệt quệ, chuẩn bị sẵn sàng mở lệnh mua. |
| 🟠 **`ND`** | **No Demand**<br>*(Tăng Thiếu Cầu)* | Nến tăng hoặc giữ giá, biên độ hẹp ($< 0.85\times$), Vol cạn kiệt dưới MA20 Vol, không có rút chân test cung. | **Cảnh Báo Hồi Phục Ảo:** Smart Money không mặn mà mua lên; tuyệt đối không mua đuổi. |
| 🟡 **`SV`** | **Stopping Volume**<br>*(Khối Lượng Dừng Giảm)* | Nến giảm sau nhịp rơi dài nhưng Vol cực đại ($> 1.8\times MA20$) kèm rút chân mạnh ($\ge 40\%$). | **Quan Sát Vùng Đáy:** Dòng tiền tổ chức bắt đầu đỡ giá hấp thụ bán tháo; chờ thêm nến Test Cung để mua. |
| 🔴 **`BC`** | **Buying Climax**<br>*(Mua Cao Trào)* | Sau nhịp tăng dốc ($\ge 12\%/5P$), Vol bùng nổ cực đại ($\ge 2.2\times MA20$) nhưng xuất hiện râu trên ($\ge 25\%$) hoặc tụt khỏi đỉnh ($Close\_pos \le 80\%$). | **Cảnh Báo Phân Phối Đỉnh:** Smart Money bán hàng cho đám đông hưng phấn; canh chốt lời, tuyệt đối không mua đuổi. |
| 🔴 **`UT`** | **Upthrust / Climax**<br>*(Bẫy Tăng Giá)* | Vượt đỉnh trong phiên nhưng bị bán dội ngược đóng cửa sát đáy ($< 35\%$) kèm Vol lớn ($\ge 1.5\times MA20$). | **Cảnh Báo Rủi Ro Cao:** Bẫy tăng giá xả hàng; chủ động chốt lời hoặc hạ tỷ trọng ngay. |
| 🔴 **`EVR-D`** | **EVR - Phân Phối Ngầm**<br>*(Effort vs Result Dumping)* | Volume rất lớn ($\ge 1.5\times MA20$) nhưng thân nến hẹp ($\le 0.8\times$), xuất hiện ở vùng đỉnh 60 phiên hoặc xa MA50 ($> 15\%$). | **Cảnh Báo Xả Ngầm:** Nỗ lực đẩy giá lớn bị lực cung chặn bán áp đảo; không mua mới, canh bán bảo toàn lãi. |
| 🔵 **`EVR-A`** | **EVR - Hấp Thụ Cung**<br>*(Effort vs Result Absorption)* | Volume rất lớn ($\ge 1.5\times MA20$) nhưng thân nến hẹp ($\le 0.8\times$), xuất hiện ở vùng nền tích lũy hoặc sát MA20/MA50. | **Tín Hiệu Gom Hàng:** Smart Money hấp thụ sạch lượng cung trôi nổi; canh mua khi xuất hiện Test Cung sau đó. |

---

## 5. BẢNG CHECKLIST TÁC NGHIỆP & KIỂM SOÁT KỶ LUẬT THỰC CHIẾN 5 BƯỚC

In hoặc mở khung **"📋 CHECKLIST TÁC NGHIỆP 5 BƯỚC"** ngay tại Sidebar trái của ứng dụng để kiểm soát kỷ luật trước khi mở vị thế:

**🚦 BƯỚC 1: XU HƯỚNG & NGÀNH**
- [ ] **1.1 Đèn Giao Thông VNI:** Đỏ = Ngừng mua; Vàng = Tối đa 50% vốn; Xanh = 100% vốn.
- [ ] **1.2 RRG Nhóm Ngành:** Ưu tiên ngành ở pha 🟢 Dẫn Dắt hoặc 🔵 Cải Thiện.

**🎯 BƯỚC 2: TẦM SOÁT DẪN SÓNG**
- [ ] **2.1 Săn Mã Kháng VNI:** Tìm mã tạo đáy trước $\ge 3$ phiên hoặc nâng đáy (Higher Low).
- [ ] **2.2 Bộ Lọc VSA / VCP:** Bắt điểm mua an toàn LPS, Test Cung, Spring (loại bỏ mã dưới MA200).
- [ ] **2.3 Lưu Radar T+5:** Bấm tick chọn lưu vào Radar để theo dõi kiểm chứng bứt phá vs bán bù.

**🔬 BƯỚC 3: PHÂN TÍCH ĐA TẦNG & AI**
- [ ] **3.1 Soi Nến Bar-by-Bar:** Đối soát Volume Delta, nến cạn cung (NS) vs tăng thiếu cầu (ND).
- [ ] **3.2 Chạy AI Multi-Agent:** Đọc kỹ góc nhìn Phản biện rủi ro (Devil's Advocate) trước khi mở lệnh.

**🛡️ BƯỚC 4: ĐI TIỀN & RỦI RO**
- [ ] **4.1 Định Cỡ Lệnh (NAV):** Nhập NAV, khống chế rủi ro $\le 1.5\%$ NAV và cắt lỗ $\le 7 - 8\%$.
- [ ] **4.2 Khóa Tỷ Lệ R:R:** Bắt buộc $R:R \ge 1.5 : 1$ theo TP1. Nếu R:R mỏng $\rightarrow$ kéo Buy Zone lùi sâu.

**💼 BƯỚC 5: SỔ LỆNH THỰC CHIẾN**
- [ ] **5.1 Lưu Vị Thế:** Nhấn "Lưu vào Sổ Giao Dịch" để đưa vào hệ thống theo dõi tự động.
- [ ] **5.2 Đèn Báo TP/SL:** Chốt lời 50% tại TP1 (+7%), chốt hết tại TP2 (+15%), cắt dứt khoát tại SL.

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

