"""
Module đồng bộ dữ liệu FireAnt EOD từ Google Drive khi chạy trên Streamlit Community Cloud.
Khi tồn tại ổ local D:\\Du lieu FireAnt, bỏ qua hoàn toàn bước tải từ Cloud.
"""

import logging
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, Union

import streamlit as st

logger = logging.getLogger(__name__)

LOCAL_FIREANT_DIR = Path(r"D:\Du lieu FireAnt")
PLACEHOLDER_IDS = {
    "1aBcDeFgHiJkLmNoPqRsTuVwXyZ012345",
    "your_file_id_here",
    "YOUR_FILE_ID",
}


def _extract_drive_file_id(raw_value: str) -> str:
    """Trích xuất Google Drive FILE_ID từ chuỗi ID thuần hoặc URL chia sẻ Google Drive."""
    val = str(raw_value or "").strip()
    if not val:
        return ""
    m = re.search(r"/file/d/([a-zA-Z0-9_-]+)", val)
    if m:
        return m.group(1)
    m = re.search(r"[?&]id=([a-zA-Z0-9_-]+)", val)
    if m:
        return m.group(1)
    return val


def _download_and_extract_eod(target_dir_str: str, file_id: str) -> Dict[str, Any]:
    """Tải eod_latest.zip từ Google Drive bằng gdown và giải nén vào target_dir."""
    if LOCAL_FIREANT_DIR.exists() and LOCAL_FIREANT_DIR.is_dir():
        return {
            "status": "local",
            "data_dir": str(LOCAL_FIREANT_DIR),
            "extracted": False,
            "files_count": 0,
        }

    clean_id = _extract_drive_file_id(file_id)
    if not clean_id or clean_id in PLACEHOLDER_IDS:
        return {
            "status": "missing_file_id",
            "data_dir": target_dir_str,
            "extracted": False,
            "error": (
                "GDRIVE_EOD_FILE_ID chưa hợp lệ hoặc đang dùng ID mẫu "
                f"('{clean_id or 'trống'}'). Vui lòng mở Google Drive -> chuột phải vào "
                "`Du_Lieu_Chung_Khoan_Hang_Ngay/cloud_eod/eod_latest.zip` -> Chia sẻ "
                "(Anyone with the link) -> copy FILE_ID từ URL `.../file/d/<FILE_ID>/view` "
                "và cập nhật vào Streamlit Cloud Secrets."
            ),
        }

    try:
        import gdown
    except ImportError as exc:
        return {
            "status": "error",
            "data_dir": target_dir_str,
            "extracted": False,
            "error": f"Thiếu thư viện gdown: {exc}",
        }

    target_dir = Path(target_dir_str)
    target_dir.mkdir(parents=True, exist_ok=True)
    zip_path = target_dir / "eod_latest.zip"

    try:
        url = clean_id if "drive.google.com" in clean_id else f"https://drive.google.com/uc?id={clean_id}"
        downloaded = gdown.download(url, str(zip_path), quiet=False)
        if not downloaded or not zip_path.exists() or zip_path.stat().st_size == 0:
            return {
                "status": "error",
                "data_dir": str(target_dir),
                "extracted": False,
                "error": "Không thể tải eod_latest.zip từ Google Drive (kiểm tra lại GDRIVE_EOD_FILE_ID hoặc quyền chia sẻ file).",
            }

        if not zipfile.is_zipfile(zip_path):
            return {
                "status": "error",
                "data_dir": str(target_dir),
                "extracted": False,
                "error": "File tải về không phải định dạng ZIP hợp lệ.",
            }

        with zipfile.ZipFile(zip_path, "r") as zf:
            members = zf.namelist()
            zf.extractall(target_dir)

        try:
            zip_path.unlink(missing_ok=True)
        except Exception:
            pass

        import datetime as _dt
        return {
            "status": "synced",
            "data_dir": str(target_dir),
            "extracted": True,
            "files_count": len(members),
            "synced_at": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    except Exception as exc:
        logger.warning("Lỗi đồng bộ Cloud EOD: %s", exc)
        return {
            "status": "error",
            "data_dir": str(target_dir),
            "extracted": False,
            "error": str(exc),
        }


@st.cache_resource(ttl=1800, show_spinner="☁️ Đang đồng bộ dữ liệu FireAnt EOD từ Google Drive...")
def _cached_ensure_cloud_eod(data_dir_str: str, file_id: str) -> Dict[str, Any]:
    return _download_and_extract_eod(data_dir_str, file_id)


def ensure_cloud_eod(data_dir: Union[str, Path], file_id: str) -> Dict[str, Any]:
    """
    Tự động tải và giải nén eod_latest.zip từ Google Drive vào `data_dir`
    khi không tìm thấy ổ D:\\Du lieu FireAnt.
    Dùng @st.cache_resource để chỉ tải 1 lần trong vòng đời server,
    nhưng tự tải lại nếu thư mục dữ liệu bị xóa mất.
    """
    target_dir = Path(data_dir)
    res = _cached_ensure_cloud_eod(str(target_dir), str(file_id or ""))
    if (
        res.get("status") == "synced"
        and not (target_dir / "AmiBroker" / "EOD" / "stock").exists()
    ):
        _cached_ensure_cloud_eod.clear()
        res = _cached_ensure_cloud_eod(str(target_dir), str(file_id or ""))
    return res


ensure_cloud_eod.clear = _cached_ensure_cloud_eod.clear
