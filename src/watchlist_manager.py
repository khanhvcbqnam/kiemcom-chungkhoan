import json
from datetime import datetime
from pathlib import Path
from typing import List

WATCHLIST_FILE = Path(__file__).resolve().parent.parent / "data" / "watchlist.json"
DEFAULT_SYMBOLS = ["VCB", "HPG", "SSI", "MBB", "MWG", "FPT", "DGC", "STB"]


def _ensure_file_exists() -> None:
    WATCHLIST_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not WATCHLIST_FILE.exists():
        initial_data = {
            "symbols": DEFAULT_SYMBOLS,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(initial_data, f, ensure_ascii=False, indent=2)


def get_watchlist() -> List[str]:
    """Lấy danh sách các mã cổ phiếu trong Watchlist."""
    try:
        _ensure_file_exists()
        with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            symbols = data.get("symbols", [])
            # Chuẩn hóa uppercase và lọc unique giữ nguyên thứ tự
            seen = set()
            clean_symbols = []
            for s in symbols:
                sym_str = str(s).strip().upper()
                if sym_str and sym_str not in seen:
                    seen.add(sym_str)
                    clean_symbols.append(sym_str)
            return clean_symbols
    except Exception as e:
        print(f"Lỗi khi đọc watchlist: {e}")
        return DEFAULT_SYMBOLS


def add_to_watchlist(symbol: str) -> bool:
    """Thêm một mã cổ phiếu vào Watchlist."""
    sym = str(symbol).strip().upper()
    if not sym:
        return False
    try:
        current_symbols = get_watchlist()
        if sym in current_symbols:
            return True
        current_symbols.append(sym)
        data = {
            "symbols": current_symbols,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Lỗi khi thêm mã vào watchlist: {e}")
        return False


def remove_from_watchlist(symbol: str) -> bool:
    """Xóa một mã cổ phiếu khỏi Watchlist."""
    sym = str(symbol).strip().upper()
    if not sym:
        return False
    try:
        current_symbols = get_watchlist()
        if sym not in current_symbols:
            return True
        current_symbols = [s for s in current_symbols if s != sym]
        data = {
            "symbols": current_symbols,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Lỗi khi xóa mã khỏi watchlist: {e}")
        return False

