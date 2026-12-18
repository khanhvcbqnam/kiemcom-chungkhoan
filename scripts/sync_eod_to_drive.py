"""
Script đồng bộ dữ liệu FireAnt EOD từ máy local lên Google Drive (eod_latest.zip)
để phục vụ chế độ chạy trên Streamlit Community Cloud.

Đóng gói từ D:\\Du lieu FireAnt:
- AmiBroker/EOD/index
- AmiBroker/EOD/stock
- AmiBroker/EOD/foreign
- AmiBroker/EOD/supplydemand
- Extra/symbols.json

Lưu thành:
    {GoogleDriveRoot}/Du_Lieu_Chung_Khoan_Hang_Ngay/cloud_eod/eod_latest.zip
"""

import argparse
import os
import sys
import zipfile
from pathlib import Path
from typing import List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.daily_autopilot import _detect_local_gdrive_root

DEFAULT_SOURCE_DIR = Path(r"D:\Du lieu FireAnt")

INCLUDE_REL_DIRS = [
    Path("AmiBroker") / "EOD" / "index",
    Path("AmiBroker") / "EOD" / "stock",
    Path("AmiBroker") / "EOD" / "foreign",
    Path("AmiBroker") / "EOD" / "supplydemand",
]

INCLUDE_REL_FILES = [
    Path("Extra") / "symbols.json",
]


def sync_eod_to_drive(
    source_dir: Path = DEFAULT_SOURCE_DIR,
    drive_root: Optional[Path] = None,
    output_zip: Optional[Path] = None,
) -> Path:
    """Nén dữ liệu FireAnt EOD thành eod_latest.zip và lưu vào Google Drive/Du_Lieu_Chung_Khoan_Hang_Ngay/cloud_eod."""
    src_root = Path(source_dir)
    if not src_root.exists():
        raise FileNotFoundError(f"Không tìm thấy thư mục nguồn FireAnt: {src_root}")

    if output_zip is not None:
        dest_zip = Path(output_zip)
    else:
        resolved_drive = Path(drive_root) if drive_root else _detect_local_gdrive_root()
        if resolved_drive is None:
            raise FileNotFoundError(
                "Không phát hiện thư mục Google Drive cục bộ (GOOGLE_DRIVE_DIR, G:\\My Drive, G:\\Drive của tôi, ...). "
                "Vui lòng truyền --drive-root hoặc thiết lập biến môi trường GOOGLE_DRIVE_DIR."
            )
        dest_zip = resolved_drive / "Du_Lieu_Chung_Khoan_Hang_Ngay" / "cloud_eod" / "eod_latest.zip"

    dest_zip.parent.mkdir(parents=True, exist_ok=True)
    import shutil
    import tempfile

    tmp_zip = Path(tempfile.gettempdir()) / f"eod_latest_{os.getpid()}.zip.tmp"

    files_to_pack: List[Path] = []
    for rel_dir in INCLUDE_REL_DIRS:
        abs_dir = src_root / rel_dir
        if abs_dir.exists() and abs_dir.is_dir():
            for f in abs_dir.rglob("*"):
                if f.is_file():
                    files_to_pack.append(f)
        else:
            print(f"[Cảnh báo] Bỏ qua thư mục không tồn tại: {abs_dir}")

    for rel_file in INCLUDE_REL_FILES:
        abs_file = src_root / rel_file
        if abs_file.exists() and abs_file.is_file():
            files_to_pack.append(abs_file)
        else:
            print(f"[Cảnh báo] Bỏ qua file không tồn tại: {abs_file}")

    if not files_to_pack:
        raise RuntimeError(f"Không có file nào để nén trong {src_root}")

    print(f"Đang nén {len(files_to_pack)} files từ {src_root}...")
    with zipfile.ZipFile(tmp_zip, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in files_to_pack:
            arcname = f.relative_to(src_root).as_posix()
            zf.write(f, arcname=arcname)

    # Ghi đè trực tiếp (in-place) nếu dest_zip đã tồn tại để Google Drive Desktop giữ nguyên FILE_ID
    try:
        with open(tmp_zip, "rb") as src_f, open(dest_zip, "wb") as dst_f:
            shutil.copyfileobj(src_f, dst_f, length=1024 * 1024)
    finally:
        tmp_zip.unlink(missing_ok=True)
    size_mb = dest_zip.stat().st_size / (1024 * 1024)
    print(f"[OK] Đã đồng bộ xong: {dest_zip} ({size_mb:.2f} MB, {len(files_to_pack)} files)")
    return dest_zip


def main() -> None:
    parser = argparse.ArgumentParser(description="Đóng gói dữ liệu FireAnt EOD lên Google Drive cho Streamlit Cloud.")
    parser.add_argument("--source-dir", type=Path, default=DEFAULT_SOURCE_DIR, help="Thư mục gốc FireAnt EOD")
    parser.add_argument("--drive-root", type=Path, default=None, help="Thư mục gốc Google Drive cục bộ")
    parser.add_argument("--output", type=Path, default=None, help="Đường dẫn file zip đầu ra (tùy chọn)")
    args = parser.parse_args()

    sync_eod_to_drive(
        source_dir=args.source_dir,
        drive_root=args.drive_root,
        output_zip=args.output,
    )


if __name__ == "__main__":
    main()
