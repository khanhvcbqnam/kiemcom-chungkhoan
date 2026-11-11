import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.data_loader import load_stock_data

PORTFOLIO_FILE = Path(__file__).resolve().parent.parent / "data" / "portfolio_positions.csv"

COLUMNS = [
    "id",
    "symbol",
    "entry_date",
    "entry_price",
    "shares",
    "stop_loss",
    "tp1",
    "tp2",
    "status",  # OPEN hoặc CLOSED
    "close_date",
    "close_price",
    "notes",
]


def _ensure_file_exists() -> None:
    PORTFOLIO_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not PORTFOLIO_FILE.exists():
        df = pd.DataFrame(columns=COLUMNS)
        df.to_csv(PORTFOLIO_FILE, index=False, encoding="utf-8-sig")


def get_all_positions() -> pd.DataFrame:
    """Đọc toàn bộ lịch sử vị thế."""
    _ensure_file_exists()
    try:
        df = pd.read_csv(PORTFOLIO_FILE, encoding="utf-8-sig", dtype=str)
        if df.empty:
            return pd.DataFrame(columns=COLUMNS)
        # Điền các cột thiếu nếu có
        for c in COLUMNS:
            if c not in df.columns:
                df[c] = ""
        # Đảm bảo các cột số học có kiểu đúng
        df["entry_price"] = pd.to_numeric(df["entry_price"], errors="coerce").fillna(0.0)
        df["shares"] = pd.to_numeric(df["shares"], errors="coerce").fillna(0).astype(int)
        df["stop_loss"] = pd.to_numeric(df["stop_loss"], errors="coerce").fillna(0.0)
        df["tp1"] = pd.to_numeric(df["tp1"], errors="coerce").fillna(0.0)
        df["tp2"] = pd.to_numeric(df["tp2"], errors="coerce").fillna(0.0)
        df["close_price"] = pd.to_numeric(df["close_price"], errors="coerce").fillna(0.0)
        df["close_date"] = df["close_date"].fillna("").astype(str)
        df["notes"] = df["notes"].fillna("").astype(str)
        return df[COLUMNS]
    except Exception as e:
        print(f"Lỗi khi đọc file portfolio_positions: {e}")
        return pd.DataFrame(columns=COLUMNS)


def get_open_positions() -> pd.DataFrame:
    """Lấy danh sách các vị thế đang mở (OPEN)."""
    df = get_all_positions()
    if df.empty:
        return df
    return df[df["status"] == "OPEN"].copy()


def add_position(
    symbol: str,
    entry_price: float,
    shares: int,
    stop_loss: float,
    tp1: float,
    tp2: float,
    entry_date: Optional[str] = None,
    notes: str = "",
) -> Dict[str, Any]:
    """Thêm một vị thế mua mới vào danh mục."""
    _ensure_file_exists()
    sym = str(symbol).strip().upper()
    if not sym or shares <= 0 or entry_price <= 0:
        return {"success": False, "message": "Thông tin vị thế không hợp lệ."}

    date_str = entry_date or datetime.now().strftime("%Y-%m-%d")
    pos_id = str(uuid.uuid4())[:8]

    new_row = {
        "id": pos_id,
        "symbol": sym,
        "entry_date": date_str,
        "entry_price": round(float(entry_price), 2),
        "shares": int(shares),
        "stop_loss": round(float(stop_loss), 2),
        "tp1": round(float(tp1), 2),
        "tp2": round(float(tp2), 2),
        "status": "OPEN",
        "close_date": "",
        "close_price": 0.0,
        "notes": notes,
    }

    try:
        df = get_all_positions()
        df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
        df.to_csv(PORTFOLIO_FILE, index=False, encoding="utf-8-sig")
        return {"success": True, "message": f"Đã ghi nhận vị thế {sym} ({shares:,} CP) thành công!", "id": pos_id}
    except Exception as e:
        return {"success": False, "message": f"Lỗi khi lưu vị thế: {e}"}


def close_position(
    pos_id: str,
    close_price: float,
    close_date: Optional[str] = None,
    notes: Optional[str] = None,
) -> Dict[str, Any]:
    """Đóng (chốt lời / cắt lỗ) một vị thế theo pos_id."""
    _ensure_file_exists()
    try:
        df = get_all_positions()
        if df.empty:
            return {"success": False, "message": "Danh mục đang trống."}

        idx = df[df["id"] == str(pos_id)].index
        if idx.empty:
            return {"success": False, "message": f"Không tìm thấy vị thế có ID '{pos_id}'."}

        row_idx = idx[0]
        # Chuyển kiểu object trước khi gán chuỗi ngày để tránh ép kiểu float
        df["status"] = df["status"].astype(str)
        df["close_date"] = df["close_date"].astype(str)
        df["notes"] = df["notes"].astype(str)

        df.at[row_idx, "status"] = "CLOSED"
        df.at[row_idx, "close_date"] = str(close_date or datetime.now().strftime("%Y-%m-%d"))
        df.at[row_idx, "close_price"] = round(float(close_price), 2)
        if notes:
            old_notes = str(df.at[row_idx, "notes"])
            df.at[row_idx, "notes"] = f"{old_notes} | {notes}".strip(" |")

        df.to_csv(PORTFOLIO_FILE, index=False, encoding="utf-8-sig")
        sym = df.at[row_idx, "symbol"]
        return {"success": True, "message": f"Đã đóng vị thế {sym} tại giá {close_price:,.2f}."}
    except Exception as e:
        return {"success": False, "message": f"Lỗi khi đóng vị thế: {e}"}


def delete_position(pos_id: str) -> Dict[str, Any]:
    """Xóa bỏ hẳn một bản ghi vị thế (nếu nhập nhầm)."""
    _ensure_file_exists()
    try:
        df = get_all_positions()
        if df.empty:
            return {"success": False, "message": "Danh mục đang trống."}

        init_len = len(df)
        df = df[df["id"] != str(pos_id)]
        if len(df) == init_len:
            return {"success": False, "message": f"Không tìm thấy vị thế '{pos_id}'."}

        df.to_csv(PORTFOLIO_FILE, index=False, encoding="utf-8-sig")
        return {"success": True, "message": f"Đã xóa vị thế {pos_id}."}
    except Exception as e:
        return {"success": False, "message": f"Lỗi khi xóa vị thế: {e}"}


def update_portfolio_pnl(data_dir: Path, as_of_date: Optional[str] = None) -> Dict[str, Any]:
    """
    Tự động cập nhật Giá thị trường mới nhất, Lãi/Lỗ và Cảnh báo hành động (TP1/TP2/SL)
    cho toàn bộ vị thế đang mở (OPEN) trong danh mục.
    """
    df_open = get_open_positions()
    if df_open.empty:
        return {
            "positions": pd.DataFrame(),
            "total_cost": 0.0,
            "total_market_val": 0.0,
            "total_pnl_val": 0.0,
            "total_pnl_pct": 0.0,
            "win_positions": 0,
            "loss_positions": 0,
            "alerts": [],
        }

    cutoff_ts = pd.to_datetime(as_of_date) if as_of_date else None

    enriched_rows = []
    alerts = []
    total_cost = 0.0
    total_market_val = 0.0
    win_count = 0
    loss_count = 0

    for _, row in df_open.iterrows():
        sym = str(row["symbol"]).strip().upper()
        entry_p = float(row["entry_price"])
        shares = int(row["shares"])
        sl_p = float(row["stop_loss"])
        tp1_p = float(row["tp1"])
        tp2_p = float(row["tp2"])
        pos_id = str(row["id"])
        e_date = str(row["entry_date"])

        # Đọc giá đóng cửa mới nhất từ DATA_DIR
        stock_df = load_stock_data(sym, data_dir, max_bars=10, include_orderflow=False)
        curr_p = entry_p
        price_date = e_date

        if stock_df is not None and not stock_df.empty:
            if cutoff_ts is not None:
                stock_df = stock_df[pd.to_datetime(stock_df["date"]) <= cutoff_ts]
            if not stock_df.empty:
                curr_p = float(stock_df["close"].iloc[-1])
                price_date = pd.to_datetime(stock_df["date"].iloc[-1]).strftime("%Y-%m-%d")

        cost_val = entry_p * shares * 1000.0
        mkt_val = curr_p * shares * 1000.0
        pnl_val = mkt_val - cost_val
        pnl_pct = ((curr_p - entry_p) / max(entry_p, 1e-4)) * 100.0

        total_cost += cost_val
        total_market_val += mkt_val

        if pnl_pct >= 0:
            win_count += 1
        else:
            loss_count += 1

        alert_status = "Bình thường (Đang giữ)"
        if sl_p > 0 and curr_p <= sl_p:
            alert_status = "🚨 CHẠM STOP LOSS (Cắt lỗ bảo vệ vốn)"
            alerts.append({
                "symbol": sym,
                "type": "STOP_LOSS",
                "message": f"🚨 Mã {sym} đã chạm hoặc thủng Stop Loss ({curr_p:,.2f} <= {sl_p:,.2f}). Lỗ {pnl_pct:.2f}%!",
            })
        elif tp2_p > 0 and curr_p >= tp2_p:
            alert_status = "🚀 CHẠM TP2 (Chốt lời toàn bộ)"
            alerts.append({
                "symbol": sym,
                "type": "TAKE_PROFIT_2",
                "message": f"🚀 Mã {sym} đã chạm mục tiêu TP2 ({curr_p:,.2f} >= {tp2_p:,.2f}). Lãi {pnl_pct:+.2f}%!",
            })
        elif tp1_p > 0 and curr_p >= tp1_p:
            alert_status = "🎯 CHẠM TP1 (Gợi ý chốt lời 50%)"
            alerts.append({
                "symbol": sym,
                "type": "TAKE_PROFIT_1",
                "message": f"🎯 Mã {sym} đã chạm mục tiêu TP1 ({curr_p:,.2f} >= {tp1_p:,.2f}). Lãi {pnl_pct:+.2f}%!",
            })

        enriched_rows.append({
            "id": pos_id,
            "Mã CK": sym,
            "Ngày Mua": e_date,
            "Giá Vốn": entry_p,
            "Khối Lượng": shares,
            "Giá Hiện Tại": round(curr_p, 2),
            "Ngày Giá": price_date,
            "Stop Loss": sl_p,
            "TP1 (1:2)": tp1_p,
            "TP2 (1:3)": tp2_p,
            "Tổng Vốn (VNĐ)": cost_val,
            "Giá Trị Hiện Tại (VNĐ)": mkt_val,
            "Lãi / Lỗ (VNĐ)": pnl_val,
            "Lãi / Lỗ (%)": round(pnl_pct, 2),
            "Cảnh Báo Hành Động": alert_status,
            "Ghi Chú": str(row.get("notes", "")),
        })

    enriched_df = pd.DataFrame(enriched_rows)
    total_pnl_val = total_market_val - total_cost
    total_pnl_pct = ((total_market_val - total_cost) / max(total_cost, 1e-4)) * 100.0 if total_cost > 0 else 0.0

    return {
        "positions": enriched_df,
        "total_cost": total_cost,
        "total_market_val": total_market_val,
        "total_pnl_val": total_pnl_val,
        "total_pnl_pct": round(total_pnl_pct, 2),
        "win_positions": win_count,
        "loss_positions": loss_count,
        "alerts": alerts,
    }
