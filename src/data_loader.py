import re
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
import pandas as pd

from config import AMIBROKER_EOD_DIR, DATA_DIR


def _normalize_col_name(col: str) -> str:
    """
    Chuẩn hóa chuỗi tên cột: bỏ dấu tiếng Việt, chuyển chữ thường, chỉ giữ chữ và số.
    Ví dụ: 'Khối Ngoại Mua' -> 'khoingooaimua', 'Dư Mua (KL)' -> 'dumua'
    """
    if not isinstance(col, str):
        col = str(col)
    col = col.strip().lower()
    col = col.replace("đ", "d").replace("Đ", "d")
    col = unicodedata.normalize("NFKD", col)
    col = "".join(c for c in col if not unicodedata.combining(c))
    col = re.sub(r"[^a-z0-9]", "", col)
    return col


# Bảng từ điển ánh xạ tên cột linh hoạt (Tiếng Việt có dấu/không dấu & Tiếng Anh)
COLUMN_ALIASES: Dict[str, List[str]] = {
    "ticker": [
        "ticker", "symbol", "macp", "mack", "ma", "macophieu", "code", "stock",
    ],
    "date": [
        "date", "datetime", "time", "ngay", "ngaygd", "ngaygiaodich",
        "tradingdate", "dt", "dtyyyymmdd",
    ],
    "open": [
        "open", "openprice", "giamo", "giamocua", "mocua", "openfixed", "o",
    ],
    "high": [
        "high", "highprice", "giacao", "giacaonhat", "caonhat", "highfixed", "h",
    ],
    "low": [
        "low", "lowprice", "giathap", "giathapnhat", "thapnhat", "lowfixed", "l",
    ],
    "close": [
        "close", "closeprice", "giadong", "giadongcua", "dongcua",
        "adjclose", "closefixed", "price", "gia", "giakhop", "last", "c",
    ],
    "volume": [
        "volume", "vol", "khoiluong", "kl", "klgd", "khoiluonggiaodich",
        "totalvolume", "klkhop", "khoiluongkhop", "nmvolume", "v",
    ],
    "bid_vol": [
        "dumua", "bidvol", "bidvolume", "tongcau", "datmua", "kldatmua",
        "khoiluongdatmua", "muachudong", "activebuy", "buyvol", "buyvolume",
        "klmua", "tongklmua",
    ],
    "ask_vol": [
        "duban", "askvol", "askvolume", "offervol", "tongcung", "datban",
        "kldatban", "khoiluongdatban", "banchudong", "activesell", "sellvol",
        "sellvolume", "klban", "tongklban",
    ],
    "foreign_buy": [
        "khoingoaimua", "foreignbuy", "foreignbuyvol", "foreignbuyvolume",
        "nnmua", "klnnmua", "nuocngoaimua", "fnbuy", "fbuy", "muann",
    ],
    "foreign_sell": [
        "khoingoaiban", "foreignsell", "foreignsellvol", "foreignsellvolume",
        "nnban", "klnnban", "nuocngoaiban", "fnsell", "fsell", "bannn",
    ],
}


def map_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Ánh xạ linh hoạt các tên cột từ file CSV/XLSX của FireAnt sang tên chuẩn:
    ['date', 'open', 'high', 'low', 'close', 'volume',
     'bid_vol', 'ask_vol', 'foreign_buy', 'foreign_sell']
    """
    df = df.copy()
    norm_to_orig: Dict[str, str] = {}
    for col in df.columns:
        norm = _normalize_col_name(col)
        if norm not in norm_to_orig:
            norm_to_orig[norm] = col

    rename_map: Dict[str, str] = {}
    used_orig_cols = set()

    for target_col, aliases in COLUMN_ALIASES.items():
        # 1. Khớp chính xác theo danh sách alias đã chuẩn hóa
        matched_orig = None
        for alias in aliases:
            if alias in norm_to_orig and norm_to_orig[alias] not in used_orig_cols:
                matched_orig = norm_to_orig[alias]
                break
        # 2. Nếu chưa khớp chính xác, kiểm tra chứa từ khóa (substring)
        if matched_orig is None:
            for norm_col, orig_col in norm_to_orig.items():
                if orig_col in used_orig_cols:
                    continue
                if any(len(alias) >= 4 and alias in norm_col for alias in aliases):
                    matched_orig = orig_col
                    break
        if matched_orig is not None:
            rename_map[matched_orig] = target_col
            used_orig_cols.add(matched_orig)

    df = df.rename(columns=rename_map)
    return df


def _parse_date_series(s: pd.Series) -> pd.Series:
    """
    Chuẩn hóa cột ngày tháng từ nhiều định dạng (YYYYMMDD, DD/MM/YYYY, YYYY-MM-DD...).
    """
    if pd.api.types.is_datetime64_any_dtype(s):
        return pd.to_datetime(s).dt.tz_localize(None)

    s_str = s.astype(str).str.strip()
    # Kiểm tra định dạng số nguyên 8 chữ số YYYYMMDD (rất phổ biến trong FireAnt/AmiBroker)
    if s_str.str.match(r"^\d{8}(\.0)?$").all():
        s_clean = s_str.str.slice(0, 8)
        return pd.to_datetime(s_clean, format="%Y%m%d", errors="coerce")

    # Thử parse chuẩn ISO hoặc tự động
    dt = pd.to_datetime(s, errors="coerce", dayfirst=False)
    if dt.isna().mean() > 0.3:
        dt = pd.to_datetime(s, errors="coerce", dayfirst=True)
    return dt.dt.tz_localize(None)


def _clean_numeric(s: pd.Series) -> pd.Series:
    """Chuyển đổi chuỗi có dấu phẩy/khoảng trắng sang float."""
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").fillna(0.0).astype(float)
    cleaned = (
        s.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace(" ", "", regex=False)
        .replace({"-": "0", "": "0", "nan": "0", "None": "0"})
    )
    return pd.to_numeric(cleaned, errors="coerce").fillna(0.0).astype(float)


def standardize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Chuẩn hóa DataFrame sau khi đã ánh xạ tên cột:
    - Chuẩn hóa cột date, loại bỏ dòng lỗi, sắp xếp tăng dần theo thời gian.
    - Đảm bảo đầy đủ các cột số học: open, high, low, close, volume,
      bid_vol, ask_vol, foreign_buy, foreign_sell.
    - Tính foreign_net và foreign_net_cum.
    """
    df = map_columns(df)

    if "date" not in df.columns:
        raise ValueError("Không tìm thấy cột Ngày (Date/Ngay) trong dữ liệu.")

    df["date"] = _parse_date_series(df["date"])
    df = df.dropna(subset=["date"]).copy()

    # Nếu chỉ có cột close mà thiếu open/high/low (ví dụ file chỉ số đơn giản)
    if "close" in df.columns:
        df["close"] = _clean_numeric(df["close"])
    else:
        raise ValueError("Không tìm thấy cột Giá đóng cửa (Close) trong dữ liệu.")

    for col in ["open", "high", "low"]:
        if col not in df.columns:
            df[col] = df["close"]
        else:
            df[col] = _clean_numeric(df[col])
            df[col] = np.where(df[col] <= 0, df["close"], df[col])

    # Đảm bảo tính hợp lệ OHLC
    df["high"] = df[["open", "high", "low", "close"]].max(axis=1)
    df["low"] = df[["open", "high", "low", "close"]].min(axis=1)

    for opt_col in [
        "volume",
        "bid_vol",
        "ask_vol",
        "foreign_buy",
        "foreign_sell",
        "foreign_buy_val",
        "foreign_sell_val",
    ]:
        if opt_col not in df.columns:
            df[opt_col] = 0.0
        else:
            df[opt_col] = _clean_numeric(df[opt_col])

    # Sắp xếp ngày tháng tăng dần & loại bỏ trùng lặp ngày
    df = df.sort_values("date", ascending=True)
    df = df.drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)

    # Tính Khối ngoại mua/bán ròng (khối lượng CP) và lũy kế
    df["foreign_net"] = df["foreign_buy"] - df["foreign_sell"]
    df["foreign_net_cum"] = df["foreign_net"].cumsum()

    # Tính Giá trị Khối ngoại mua/bán ròng (VNĐ)
    # Nếu file CSV không có cột giá trị NN riêng, ước tính = KL * close * 1000 VNĐ
    has_fn_val = (df["foreign_buy_val"] > 0) | (df["foreign_sell_val"] > 0)
    price_vnd = np.where(df["close"] < 1000, df["close"] * 1000.0, df["close"])
    df["foreign_buy_val"] = np.where(has_fn_val, df["foreign_buy_val"], df["foreign_buy"] * price_vnd)
    df["foreign_sell_val"] = np.where(has_fn_val, df["foreign_sell_val"], df["foreign_sell"] * price_vnd)
    df["foreign_net_val"] = df["foreign_buy_val"] - df["foreign_sell_val"]

    return df


# ==============================================================================
# ĐỌC DỮ LIỆU NHỊ PHÂN NATIVE CỦA FIREANT METAKIT / AMIBROKER (.dat)
# ==============================================================================
_DAT_DTYPE = np.dtype([
    ("date", "<u4"),
    ("time", "<u4"),
    ("open", "<f4"),
    ("high", "<f4"),
    ("low", "<f4"),
    ("close", "<f4"),
    ("volume", "<f4"),
    ("open_int", "<f4"),
])


def _read_amibroker_dat_raw(file_path: Path, tail_records: Optional[int] = None) -> Optional[np.ndarray]:
    """
    Đọc nhanh file nhị phân 32-byte/record của FireAnt MetaKit (.dat) bằng numpy.
    Record 0 là header chứa số lượng bản ghi; từ Record 1 trở đi là dữ liệu.
    Nếu truyền `tail_records`, chỉ đọc phần cuối của file để tăng tốc độ I/O gấp nhiều lần.
    """
    if not file_path.exists():
        return None
    try:
        file_size = file_path.stat().st_size
        if file_size < 64 or file_size % 32 != 0:
            return None
        total_records = file_size // 32
        if tail_records is not None and total_records > (tail_records + 8):
            read_recs = tail_records + 8
            offset = (total_records - read_recs) * 32
            with file_path.open("rb") as f:
                f.seek(offset)
                raw = f.read(read_recs * 32)
            arr = np.frombuffer(raw, dtype=_DAT_DTYPE)
        else:
            raw = file_path.read_bytes()
            arr = np.frombuffer(raw, dtype=_DAT_DTYPE)[1:]
        valid_mask = (arr["date"] >= 19900101) & (arr["date"] <= 20991231) & (arr["close"] > 0)
        return arr[valid_mask]
    except Exception:
        return None


def _load_from_amibroker_eod(
    symbol: str,
    data_dir: Path = DATA_DIR,
    max_bars: Optional[int] = None,
    include_orderflow: bool = True,
) -> Optional[pd.DataFrame]:
    """
    Tải và ghép nối tự động dữ liệu từ cấu trúc FireAnt MetaKit EOD:
    - Giá & Khối lượng: AmiBroker/EOD/stock/{SYMBOL}.dat hoặc index/{SYMBOL}.dat
    - Khối ngoại (_NN): AmiBroker/EOD/foreign/{SYMBOL}_NN.dat (Close = NN Mua, Open = NN Bán)
    - Cung cầu (_CC):   AmiBroker/EOD/supplydemand/{SYMBOL}_CC.dat (Close = Đặt Mua, Open = Đặt Bán)
    """
    eod_dir = data_dir / "AmiBroker" / "EOD"
    if not eod_dir.exists():
        return None

    sym = symbol.upper().strip()
    price_path = eod_dir / "stock" / f"{sym}.dat"
    if not price_path.exists():
        price_path = eod_dir / "index" / f"{sym}.dat"
    if not price_path.exists():
        return None

    arr = _read_amibroker_dat_raw(price_path, tail_records=max_bars)
    if arr is None or len(arr) == 0:
        return None

    if max_bars is not None and len(arr) > max_bars:
        arr = arr[-max_bars:]

    min_date_int = int(arr["date"][0])

    df = pd.DataFrame({
        "date_int": arr["date"].astype(np.int64),
        "open": arr["open"].astype(np.float64),
        "high": arr["high"].astype(np.float64),
        "low": arr["low"].astype(np.float64),
        "close": arr["close"].astype(np.float64),
        "volume": arr["volume"].astype(np.float64),
    })

    if include_orderflow:
        # Ghép dữ liệu Khối ngoại ({SYM}_NN.dat) nếu có
        nn_path = eod_dir / "foreign" / f"{sym}_NN.dat"
        nn_arr = _read_amibroker_dat_raw(nn_path, tail_records=max_bars) if nn_path.exists() else None
        if nn_arr is not None and len(nn_arr) > 0:
            nn_arr = nn_arr[nn_arr["date"] >= min_date_int]
            nn_df = pd.DataFrame({
                "date_int": nn_arr["date"].astype(np.int64),
                "foreign_buy": nn_arr["close"].astype(np.float64),
                "foreign_sell": nn_arr["open"].astype(np.float64),
                "foreign_buy_val": nn_arr["open_int"].astype(np.float64),
                "foreign_sell_val": nn_arr["volume"].astype(np.float64),
            }).drop_duplicates(subset=["date_int"], keep="last")
            df = df.merge(nn_df, on="date_int", how="left")
            for c in ("foreign_buy", "foreign_sell", "foreign_buy_val", "foreign_sell_val"):
                df[c] = df[c].fillna(0.0)
        else:
            df["foreign_buy"] = 0.0
            df["foreign_sell"] = 0.0
            df["foreign_buy_val"] = 0.0
            df["foreign_sell_val"] = 0.0

        # Ghép dữ liệu Cung Cầu - Đặt Mua / Đặt Bán ({SYM}_CC.dat) nếu có
        cc_path = eod_dir / "supplydemand" / f"{sym}_CC.dat"
        cc_arr = _read_amibroker_dat_raw(cc_path, tail_records=max_bars) if cc_path.exists() else None
        if cc_arr is not None and len(cc_arr) > 0:
            cc_arr = cc_arr[cc_arr["date"] >= min_date_int]
            cc_df = pd.DataFrame({
                "date_int": cc_arr["date"].astype(np.int64),
                "bid_vol": cc_arr["close"].astype(np.float64),
                "ask_vol": cc_arr["open"].astype(np.float64),
            }).drop_duplicates(subset=["date_int"], keep="last")
            df = df.merge(cc_df, on="date_int", how="left")
            df["bid_vol"] = df["bid_vol"].fillna(0.0)
            df["ask_vol"] = df["ask_vol"].fillna(0.0)
        else:
            df["bid_vol"] = 0.0
            df["ask_vol"] = 0.0
    else:
        df["foreign_buy"] = 0.0
        df["foreign_sell"] = 0.0
        df["foreign_buy_val"] = 0.0
        df["foreign_sell_val"] = 0.0
        df["bid_vol"] = 0.0
        df["ask_vol"] = 0.0

    df["date"] = pd.to_datetime(df["date_int"].astype(str), format="%Y%m%d", errors="coerce")
    df = df.drop(columns=["date_int"]).dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    df["foreign_net"] = df["foreign_buy"] - df["foreign_sell"]
    df["foreign_net_cum"] = df["foreign_net"].cumsum()
    df["foreign_net_val"] = df["foreign_buy_val"] - df["foreign_sell_val"]
    return df


# ==============================================================================
# QUÉT VÀ ĐỌC DỮ LIỆU TỪ THƯ MỤC DATA_DIR (HỖ TRỢ CSV, XLSX VÀ FIREANT .DAT)
# ==============================================================================
_SYMBOLS_CACHE: Dict[str, Dict[str, Path]] = {}


def scan_available_symbols(data_dir: Path = DATA_DIR, use_cache: bool = True) -> Dict[str, Path]:
    """
    Quét toàn bộ các file .csv, .xlsx trong DATA_DIR (và thư mục con).
    Nếu có file .csv/.xlsx sẽ ưu tiên đưa vào danh sách; đồng thời bổ sung các mã
    từ AmiBroker/EOD/stock/*.dat và index/*.dat nếu có trong DATA_DIR.
    Trả về dict: { "MÃ_CK": Path_tới_file }.
    """
    cache_key = str(data_dir.resolve()) if data_dir.exists() else str(data_dir)
    if use_cache and cache_key in _SYMBOLS_CACHE:
        return _SYMBOLS_CACHE[cache_key]

    symbol_map: Dict[str, Path] = {}
    if not data_dir.exists():
        return symbol_map

    # 1. Quét file .csv và .xlsx ở cấp thư mục gốc DATA_DIR và các thư mục con không phải nhị phân AmiBroker
    skip_dirs = {"amibroker", "fa_daily", "extra", "watchlists"} | {
        str(i) for i in range(10)
    } | {chr(c) for c in range(ord("a"), ord("z") + 1)}

    for ext in ("*.csv", "*.xlsx", "*.xls"):
        for file_path in data_dir.glob(ext):
            if not file_path.name.startswith("~$"):
                sym = file_path.stem.upper().strip()
                if not sym.endswith(("_NN", "_CC")):
                    symbol_map[sym] = file_path

    for sub in data_dir.iterdir():
        if sub.is_dir() and sub.name.lower() not in skip_dirs:
            for ext in ("*.csv", "*.xlsx", "*.xls"):
                for file_path in sub.rglob(ext):
                    if not file_path.name.startswith("~$"):
                        sym = file_path.stem.upper().strip()
                        if not sym.endswith(("_NN", "_CC")):
                            symbol_map[sym] = file_path

    # 2. Quét thêm kho dữ liệu chuẩn FireAnt MetaKit (AmiBroker/EOD) nếu tồn tại
    eod_dir = data_dir / "AmiBroker" / "EOD"
    if eod_dir.exists():
        for folder in ("index", "stock"):
            sub_dir = eod_dir / folder
            if sub_dir.exists():
                for dat_file in sub_dir.glob("*.dat"):
                    sym = dat_file.stem.upper().strip()
                    if sym not in symbol_map:
                        symbol_map[sym] = dat_file

    sorted_map = dict(sorted(symbol_map.items()))
    if sorted_map:
        _SYMBOLS_CACHE[cache_key] = sorted_map
    return sorted_map


def load_stock_data(
    symbol_or_path: Union[str, Path],
    data_dir: Path = DATA_DIR,
    max_bars: Optional[int] = None,
    include_orderflow: bool = True,
) -> Optional[pd.DataFrame]:
    """
    Đọc và chuẩn hóa dữ liệu của 1 mã cổ phiếu hoặc chỉ số từ:
    - Đường dẫn file trực tiếp (.csv, .xlsx, .dat)
    - Hoặc tên mã cổ phiếu (tự động tìm trong DATA_DIR với tốc độ O(1))
    """
    file_path: Optional[Path] = None
    symbol: str = ""

    if isinstance(symbol_or_path, Path) or (
        isinstance(symbol_or_path, str)
        and (
            symbol_or_path.endswith((".csv", ".xlsx", ".xls", ".dat"))
            or "\\" in symbol_or_path
            or "/" in symbol_or_path
        )
    ):
        file_path = Path(symbol_or_path)
        symbol = file_path.stem.upper().strip()
    else:
        symbol = str(symbol_or_path).upper().strip()
        # 1. Kiểm tra file CSV/XLSX trực tiếp
        for ext in (".csv", ".xlsx", ".xls"):
            candidate = data_dir / f"{symbol}{ext}"
            if candidate.exists():
                file_path = candidate
                break
        # 2. Kiểm tra trực tiếp O(1) trong AmiBroker/EOD/stock và index
        if file_path is None:
            for folder in ("stock", "index"):
                dat_candidate = data_dir / "AmiBroker" / "EOD" / folder / f"{symbol}.dat"
                if dat_candidate.exists():
                    file_path = dat_candidate
                    break
        # 3. Nếu vẫn chưa thấy, tra trong bảng symbol cache
        if file_path is None:
            symbols_dict = scan_available_symbols(data_dir)
            file_path = symbols_dict.get(symbol)

    if file_path is None or not file_path.exists():
        # Thử fallback sang AmiBroker EOD
        df = _load_from_amibroker_eod(
            symbol, data_dir=data_dir, max_bars=max_bars, include_orderflow=include_orderflow
        )
        if df is not None and max_bars is not None and len(df) > max_bars:
            df = df.iloc[-max_bars:].reset_index(drop=True)
            df["foreign_net_cum"] = df["foreign_net"].cumsum()
        return df

    suffix = file_path.suffix.lower()
    try:
        if suffix == ".dat":
            df = _load_from_amibroker_eod(
                symbol, data_dir=data_dir, max_bars=max_bars, include_orderflow=include_orderflow
            )
            if df is None:
                # Đọc file .dat đơn lẻ nếu không nằm trong cấu trúc EOD chuẩn
                arr = _read_amibroker_dat_raw(file_path, tail_records=max_bars)
                if arr is None or len(arr) == 0:
                    return None
                df = pd.DataFrame({
                    "date": pd.to_datetime(arr["date"].astype(str), format="%Y%m%d", errors="coerce"),
                    "open": arr["open"].astype(np.float64),
                    "high": arr["high"].astype(np.float64),
                    "low": arr["low"].astype(np.float64),
                    "close": arr["close"].astype(np.float64),
                    "volume": arr["volume"].astype(np.float64),
                })
                df = standardize_dataframe(df)
        elif suffix == ".csv":
            try:
                raw_df = pd.read_csv(file_path, encoding="utf-8")
            except UnicodeDecodeError:
                raw_df = pd.read_csv(file_path, encoding="utf-8-sig")
            df = standardize_dataframe(raw_df)
        elif suffix in (".xlsx", ".xls"):
            raw_df = pd.read_excel(file_path)
            df = standardize_dataframe(raw_df)
        else:
            return None

        if df is not None and max_bars is not None and len(df) > max_bars:
            df = df.iloc[-max_bars:].reset_index(drop=True)
            df["foreign_net_cum"] = df["foreign_net"].cumsum()
        return df
    except Exception:
        return None


def resample_weekly(df: pd.DataFrame) -> pd.DataFrame:
    """
    Hàm resample_weekly(df): Tự động tổng hợp dữ liệu nến tuần (W1) từ dữ liệu ngày (D1)
    phục vụ phân tích đa khung thời gian (Wyckoff Phase / Xu hướng chủ đạo).
    """
    if df is None or df.empty:
        return pd.DataFrame()

    w_df = df.copy()
    w_df["date"] = pd.to_datetime(w_df["date"])
    w_df = w_df.sort_values("date").set_index("date")

    agg_dict = {
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last",
        "volume": "sum",
    }
    for col in ["bid_vol", "ask_vol", "foreign_buy", "foreign_sell", "foreign_net"]:
        if col in w_df.columns:
            agg_dict[col] = "sum"

    weekly = w_df.resample("W-FRI").agg(agg_dict)
    weekly = weekly.dropna(subset=["open", "close"]).reset_index()

    if "foreign_buy" in weekly.columns and "foreign_sell" in weekly.columns:
        weekly["foreign_net"] = weekly["foreign_buy"] - weekly["foreign_sell"]
        weekly["foreign_net_cum"] = weekly["foreign_net"].cumsum()
    else:
        weekly["foreign_net"] = 0.0
        weekly["foreign_net_cum"] = 0.0

    return weekly

