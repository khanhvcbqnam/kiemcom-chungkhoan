"""
Module đồng bộ dữ liệu FireAnt EOD từ Google Drive khi chạy trên Streamlit Community Cloud.
Khi tồn tại ổ local D:\\Du lieu FireAnt, bỏ qua hoàn toàn bước tải từ Cloud.
"""

import logging
import zipfile
from pathlib import Path
from typing import Any, Dict, Union

import streamlit as st

logger = logging.getLogger(__name__)

LOCAL_FIREANT_DIR = Path(r"D:\Du lieu FireAnt")


def _download_and_extract_eod(target_dir_str: str, file_id: str) -> Dict[str, Any]:
    """Tải eod_latest.zip từ Google Drive bằng gdown và giải nén vào target_dir."""
    if LOCAL_FIREANT_DIR.exists() and LOCAL_FIREANT_DIR.is_dir():
        return {
            "status": "local",
            "data_dir": str(LOCAL_FIREANT_DIR),
            "extracted": False,
            "files_count": 0,
        }

    clean_id = str(file_id or "").strip()
    if not clean_id:
        return {
            "status": "missing_file_id",
            "data_dir": target_dir_str,
            "extracted": False,
            "error": "Chưa cấu hình GDRIVE_EOD_FILE_ID trong st.secrets hoặc biến môi trường.",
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
        url = f"https://drive.google.com/uc?id={clean_id}"
        downloaded = gdown.download(url=url, output=str(zip_path), quiet=True, fuzzy=True)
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

        return {
            "status": "synced",
            "data_dir": str(target_dir),
            "extracted": True,
            "files_count": len(members),
        }
    except Exception as exc:
        logger.warning("Lỗi đồng bộ Cloud EOD: %s", exc)
        return {
            "status": "error",
            "data_dir": str(target_dir),
            "extracted": False,
            "error": str(exc),
        }


@st.cache_resource(show_spinner="☁️ Đang đồng bộ dữ liệu FireAnt EOD từ Google Drive...")
def ensure_cloud_eod(data_dir: Union[str, Path], file_id: str) -> Dict[str, Any]:
    """
    Tự động tải và giải nén eod_latest.zip từ Google Drive vào `data_dir`
    khi không tìm thấy ổ D:\\Du lieu FireAnt.
    Dùng @st.cache_resource để chỉ tải 1 lần trong vòng đời server.
    """
    return _download_and_extract_eod(str(data_dir), str(file_id or ""))
