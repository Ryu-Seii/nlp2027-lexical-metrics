#修改编码
# src/io_utils.py
from __future__ import annotations
from pathlib import Path

# 你学生最常见的编码：utf-8 / utf-8-sig / cp932(shift-jis) / euc_jp / gbk 等
CANDIDATE_ENCODINGS = (
    "utf-8",
    "utf-8-sig",
    "cp932",
    "shift_jis",
    "euc_jp",
    "iso2022_jp",
    "gbk",
    "big5",
)

def decode_to_text(raw: bytes) -> str:
    """
    bytes -> str
    依次尝试多种常见编码；全部失败则 utf-8 replace 兜底，确保流程不中断。
    """
    for enc in CANDIDATE_ENCODINGS:
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def normalize_text(text: str) -> str:
    """
    Normalize text before NLP processing:
    - remove BOM
    - remove UTF-16 NUL characters
    - normalize newlines
    - remove obvious non-printable chars
    """
    if not text:
        return ""

    # 去 BOM
    text = text.replace("\ufeff", "")

    # 🔥 关键：去 UTF-16 / Windows 残留的 NUL
    text = text.replace("\x00", "")

    # 统一换行
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    return text
def read_text_auto(path: Path) -> str:
    """
    从文件读取并自动解码为 str（内部等价于 UTF-8 文本语义）"""
    raw = path.read_bytes()
    text = decode_to_text(raw)
    return normalize_text(text)
def write_utf8(path: Path, text: str) -> None:
    """
    统一用 UTF-8 保存
    """
    path.write_text(text, encoding="utf-8")

def normalize_file_to_utf8(src: Path, dst: Path) -> None:
    """
    把源文件转存为 UTF-8 文件（如果你确实需要“物理转换文件”）
    """
    text = read_text_auto(src)
    dst.parent.mkdir(parents=True, exist_ok=True)
    write_utf8(dst, text)