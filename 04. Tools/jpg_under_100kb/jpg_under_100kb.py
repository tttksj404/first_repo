#!/usr/bin/env python3
"""JPG/JPEG를 로컬에서 100,000바이트 미만으로 변환하는 macOS 도구.

이미지 내용은 분석하지 않고 macOS 기본 도구인 sips에 변환만 맡긴다.
인자를 붙여 실행하면 CLI, 인자 없이 실행하면 파일 선택 GUI가 열린다.
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path


TARGET_BYTES = 100_000
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg"}

# 큰 순서로 시도해 가능한 한 해상도를 유지한다.
MAX_DIMENSIONS = (2400, 2000, 1800, 1600, 1400, 1200, 1000, 900, 800, 700, 600, 500, 400, 320, 240)


@dataclass(frozen=True)
class CompressionResult:
    source: Path
    output: Path
    size_bytes: int
    quality: int
    max_dimension: int


class CompressionError(RuntimeError):
    """사용자에게 보여줄 수 있는 압축 오류."""


def _run_sips(source: Path, destination: Path, max_dimension: int, quality: int) -> None:
    command = [
        "/usr/bin/sips",
        "-s",
        "format",
        "jpeg",
        "-s",
        "formatOptions",
        str(quality),
        "-Z",
        str(max_dimension),
        str(source),
        "--out",
        str(destination),
    ]
    completed = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if completed.returncode != 0 or not destination.is_file():
        detail = completed.stderr.strip() or completed.stdout.strip() or "sips 변환 실패"
        raise CompressionError(detail)


def _source_max_dimension(source: Path) -> int | None:
    """sips 메타데이터에서 실제 긴 변을 읽는다. 실패해도 압축은 계속한다."""
    completed = subprocess.run(
        ["/usr/bin/sips", "-g", "pixelWidth", "-g", "pixelHeight", str(source)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    values: list[int] = []
    for line in completed.stdout.splitlines():
        if ":" not in line:
            continue
        _, value = line.rsplit(":", 1)
        try:
            values.append(int(value.strip()))
        except ValueError:
            continue
    return max(values) if len(values) == 2 else None


def _available_output(source: Path, requested: Path | None = None) -> Path:
    if requested is not None:
        return requested.with_suffix(".jpg")

    base = source.with_name(f"{source.stem}_under_100kb.jpg")
    if not base.exists():
        return base
    for index in range(2, 1000):
        candidate = source.with_name(f"{source.stem}_under_100kb_{index}.jpg")
        if not candidate.exists():
            return candidate
    raise CompressionError("같은 이름의 출력 파일이 너무 많습니다.")


def compress_jpg(source: str | Path, output: str | Path | None = None) -> CompressionResult:
    """JPG/JPEG를 100,000바이트 미만의 JPG로 저장한다."""
    source_path = Path(source).expanduser().resolve()
    if source_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise CompressionError("JPG 또는 JPEG 파일만 선택할 수 있습니다.")
    if not source_path.is_file():
        raise CompressionError(f"파일을 찾을 수 없습니다: {source_path}")
    if not Path("/usr/bin/sips").is_file():
        raise CompressionError("macOS 기본 도구 sips를 찾을 수 없습니다.")

    output_path = _available_output(source_path, Path(output).expanduser().resolve() if output else None)
    if output_path == source_path:
        raise CompressionError("원본 파일을 덮어쓸 수 없습니다. 다른 출력 경로를 지정하세요.")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    source_dimension = _source_max_dimension(source_path)

    # 각 해상도에서 100KB를 만족하는 최고 품질을 이진 탐색한다.
    # 후보 중 해상도와 품질을 함께 고려해 가장 균형 좋은 결과를 선택한다.
    best: tuple[float, Path, int, int, int] | None = None
    with tempfile.TemporaryDirectory(prefix="jpg_under_100kb_") as temp_dir:
        candidate = Path(temp_dir) / "candidate.jpg"
        best_candidate = Path(temp_dir) / "best.jpg"

        for requested_dimension in MAX_DIMENSIONS:
            effective_dimension = min(source_dimension or requested_dimension, requested_dimension)

            # 현재 후보보다 작은 해상도에서 품질 100을 써도 점수가 올라갈 수
            # 없으면 더 이상 sips를 실행하지 않아 처리 시간을 줄인다.
            if best is not None and effective_dimension * math.sqrt(100) <= best[0]:
                break

            _run_sips(source_path, candidate, requested_dimension, 10)
            if candidate.stat().st_size >= TARGET_BYTES:
                continue

            _run_sips(source_path, candidate, requested_dimension, 100)
            if candidate.stat().st_size < TARGET_BYTES:
                best_quality = 100
            else:
                low, high = 10, 100
                best_quality = 10
                while high - low > 1:
                    middle = (low + high) // 2
                    _run_sips(source_path, candidate, requested_dimension, middle)
                    if candidate.stat().st_size < TARGET_BYTES:
                        best_quality = middle
                        low = middle
                    else:
                        high = middle

            _run_sips(source_path, candidate, requested_dimension, best_quality)
            size_bytes = candidate.stat().st_size
            if size_bytes >= TARGET_BYTES:
                continue

            # 해상도와 품질의 균형 점수. 품질 0~100, 긴 변 픽셀 수를 반영한다.
            score = effective_dimension * math.sqrt(best_quality)
            if best is None or score > best[0]:
                shutil.copyfile(candidate, best_candidate)
                best = (score, best_candidate, size_bytes, best_quality, requested_dimension)

            # 충분한 해상도에서 높은 품질을 찾았으면 불필요한 sips 실행을 줄인다.
            if best_quality >= 85 and effective_dimension >= 1000:
                break

        if best is None:
            raise CompressionError("100KB 미만으로 만들 수 있는 JPG 결과를 찾지 못했습니다.")

        _, winning_candidate, size_bytes, quality, max_dimension = best
        shutil.copyfile(winning_candidate, output_path)

    final_size = output_path.stat().st_size
    if final_size >= TARGET_BYTES:
        output_path.unlink(missing_ok=True)
        raise CompressionError("최종 파일이 100KB 미만인지 확인하지 못했습니다.")

    return CompressionResult(source_path, output_path, final_size, quality, max_dimension)


def _format_size(size_bytes: int) -> str:
    return f"{size_bytes / 1000:.1f}KB"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JPG/JPEG를 100KB 미만 JPG로 변환합니다.")
    parser.add_argument("files", nargs="*", help="변환할 JPG/JPEG 파일 경로")
    parser.add_argument("-o", "--output", help="파일 1개 선택 시 출력 파일 경로")
    return parser


def _run_cli(files: list[str], output: str | None) -> int:
    if not files:
        return _run_gui()
    if output and len(files) != 1:
        print("--output은 파일 1개를 처리할 때만 사용할 수 있습니다.", file=sys.stderr)
        return 2

    failed = False
    for file_path in files:
        try:
            result = compress_jpg(file_path, output)
        except (CompressionError, OSError) as error:
            print(f"실패: {file_path} — {error}", file=sys.stderr)
            failed = True
        else:
            print(
                f"완료: {result.output} ({_format_size(result.size_bytes)}, "
                f"품질 {result.quality}, 긴 변 {result.max_dimension}px)"
            )
    return 1 if failed else 0


def _run_gui() -> int:
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
    except ImportError as error:
        print(f"GUI를 열 수 없습니다: {error}", file=sys.stderr)
        return 1

    root = tk.Tk()
    root.title("JPG 100KB 이하 변환기")
    root.geometry("520x260")
    root.resizable(False, False)

    title = tk.Label(root, text="JPG/JPEG를 100KB 미만 JPG로 변환", font=("AppleGothic", 16, "bold"))
    title.pack(pady=(28, 10))
    description = tk.Label(root, text="파일은 이 Mac 안에서만 처리됩니다. 원본은 유지됩니다.")
    description.pack(pady=(0, 20))
    status = tk.StringVar(value="JPG 또는 JPEG 파일을 선택하세요.")
    status_label = tk.Label(root, textvariable=status, wraplength=460)
    status_label.pack(pady=8)

    def choose_files() -> None:
        paths = filedialog.askopenfilenames(
            title="변환할 JPG/JPEG 선택",
            filetypes=[("JPG/JPEG", "*.jpg *.JPG *.jpeg *.JPEG")],
        )
        if not paths:
            return
        button.configure(state=tk.DISABLED)
        root.update_idletasks()
        completed: list[str] = []
        errors: list[str] = []
        for path in paths:
            try:
                result = compress_jpg(path)
            except (CompressionError, OSError) as error:
                errors.append(f"{Path(path).name}: {error}")
            else:
                completed.append(f"{result.output.name} ({_format_size(result.size_bytes)})")
        button.configure(state=tk.NORMAL)
        status.set(f"완료 {len(completed)}개 / 실패 {len(errors)}개")
        details = "\n".join(completed + errors)
        if errors:
            messagebox.showwarning("변환 결과", details)
        else:
            messagebox.showinfo("변환 완료", details)

    button = tk.Button(root, text="JPG/JPEG 파일 선택", command=choose_files, width=24, height=2)
    button.pack(pady=12)
    root.mainloop()
    return 0


def main() -> int:
    args = _build_parser().parse_args()
    return _run_cli(args.files, args.output)


if __name__ == "__main__":
    raise SystemExit(main())
