import os
import re
import csv
from typing import Dict, List, Iterable, Tuple, Optional


DEFAULT_ENCODING_CANDIDATES = ["utf-8", "utf-8-sig", "cp949", "euc-kr", "latin-1"]


def parse_csv_list(s: str) -> List[str]:
    if not s:
        return []
    return [x.strip() for x in s.split(",") if x.strip()]


def normalize_ext_list(exts: List[str]) -> List[str]:
    out = []
    for e in exts:
        e = e.strip().lower()
        if not e:
            continue
        if e.startswith("."):
            e = e[1:]
        out.append(e)
    return out


def is_dot_hidden(path: str) -> bool:
    # Windows hidden attribute까지는 여기서 다루지 않고, dotfile 기준으로만 처리
    base = os.path.basename(path)
    return base.startswith(".")


def should_exclude_dir(dir_name: str, exclude_dirs: List[str]) -> bool:
    dn = (dir_name or "").strip().lower()
    return any(dn == x.lower() for x in exclude_dirs if x)


def should_include_file(path: str, include_exts: List[str]) -> bool:
    if not include_exts:
        return True
    ext = os.path.splitext(path)[1].lower()
    if ext.startswith("."):
        ext = ext[1:]
    return ext in include_exts


def is_probably_binary(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            chunk = f.read(2048)
        return b"\x00" in chunk
    except Exception:
        return True


def choose_encoding(path: str, candidates: List[str]) -> str:
    for enc in candidates:
        try:
            with open(path, "r", encoding=enc, errors="strict") as f:
                f.read(4096)
            return enc
        except Exception:
            continue
    return "utf-8"


def compile_pattern(
    keyword: str, *, regex: bool, whole_word: bool, ignore_case: bool
) -> re.Pattern:
    if regex:
        pat = keyword
    else:
        pat = re.escape(keyword)

    if whole_word:
        pat = r"\b" + pat + r"\b"

    flags = re.MULTILINE
    if ignore_case:
        flags |= re.IGNORECASE

    return re.compile(pat, flags)


def iter_target_files(
    root_path: str,
    *,
    include_exts: List[str],
    exclude_dirs: List[str],
    include_hidden: bool,
    max_size_bytes: Optional[int],
) -> Iterable[str]:
    # os.walk에서 dirnames를 in-place 수정하면 하위 순회 제외 가능
    for cur, dirnames, filenames in os.walk(root_path):
        # 디렉토리 필터
        pruned = []
        for d in dirnames:
            if not include_hidden and d.startswith("."):
                continue
            if should_exclude_dir(d, exclude_dirs):
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for fn in filenames:
            full = os.path.join(cur, fn)

            if not include_hidden and is_dot_hidden(full):
                continue

            if not should_include_file(full, include_exts):
                continue

            try:
                if max_size_bytes is not None:
                    if os.path.getsize(full) > max_size_bytes:
                        continue
            except Exception:
                continue

            # 바이너리 스킵
            if is_probably_binary(full):
                continue

            yield full


def find_matches_in_file(
    path: str,
    *,
    pattern: re.Pattern,
    encoding_candidates: List[str],
    max_preview_len: int = 240,
) -> List[Dict]:
    """
    반환: [
      { "path":..., "line_no":..., "line_text":..., "hits":..., "spans":[(s,e),...] }
    ]
    """
    enc = choose_encoding(path, encoding_candidates)
    out: List[Dict] = []

    try:
        with open(path, "r", encoding=enc, errors="replace") as f:
            for i, line in enumerate(f, start=1):
                m = list(pattern.finditer(line))
                if not m:
                    continue
                spans = [(x.start(), x.end()) for x in m]
                preview = line.rstrip("\n").rstrip("\r")
                preview = preview.strip()
                if len(preview) > max_preview_len:
                    preview = preview[: max_preview_len - 3] + "..."
                out.append(
                    {
                        "path": path,
                        "line_no": i,
                        "line_text": line.rstrip("\n").rstrip("\r"),
                        "preview": preview,
                        "hits": len(m),
                        "encoding": enc,
                        "spans": spans,
                    }
                )
    except Exception:
        return []

    return out


def extract_context_snippet(
    path: str,
    *,
    target_line_no: int,
    context_lines: int,
    encoding_candidates: List[str],
) -> Tuple[str, int]:
    """
    반환: (snippet_text, snippet_start_line_no)
    """
    enc = choose_encoding(path, encoding_candidates)
    lines: List[str] = []
    try:
        with open(path, "r", encoding=enc, errors="replace") as f:
            lines = f.read().splitlines()
    except Exception:
        return ("(파일을 읽을 수 없습니다.)", 0)

    if not lines:
        return ("(빈 파일)", 0)

    total = len(lines)
    line_no = max(1, min(target_line_no, total))
    start = max(1, line_no - context_lines)
    end = min(total, line_no + context_lines)

    snippet_lines = []
    for ln in range(start, end + 1):
        snippet_lines.append(lines[ln - 1])

    return ("\n".join(snippet_lines), start)


def export_results_to_csv(rows: List[Dict], csv_path: str, root_path: str = "") -> int:
    """
    rows: match dict list
    컬럼: file(relative), line, hits, preview
    """
    try:
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "line", "hits", "preview"])
            for r in rows:
                p = r.get("path", "")
                if root_path:
                    try:
                        p = os.path.relpath(p, root_path)
                    except Exception:
                        pass
                w.writerow(
                    [p, r.get("line_no", ""), r.get("hits", ""), r.get("preview", "")]
                )
        return len(rows)
    except Exception:
        return 0
