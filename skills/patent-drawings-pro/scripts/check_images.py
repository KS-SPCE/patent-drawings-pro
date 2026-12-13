"""Inspect one exported drawing set, directly in a folder or ZIP. Requires Pillow."""

import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from PIL import Image


FORMATS = {".png": "PNG", ".jpg": "JPEG", ".jpeg": "JPEG", ".tif": "TIFF", ".tiff": "TIFF"}


def inspect_image(image, name, args, failures):
    image.load()
    dpi = image.info.get("dpi")
    compression = image.info.get("compression")
    width, height = image.size
    print(f"{name}  {image.format}  {width}×{height}  {image.mode}  DPI {dpi}  {compression or ''}")
    if image.format != FORMATS[Path(name).suffix.lower()]:
        failures.append(f"{name} 的格式与扩展名不符")
    if getattr(image, "n_frames", 1) != 1:
        failures.append(f"{name} 包含 {image.n_frames} 帧或页，要求单图")
    if args.dpi and (not dpi or len(dpi) != 2 or any(abs(v - args.dpi) > 0.05 for v in dpi)):
        failures.append(f"{name} 的双向分辨率与 {args.dpi} DPI 不符或缺失")
    if args.group4:
        if image.format != "TIFF" or image.mode != "1" or image.tag_v2.get(259) != 4:
            failures.append(f"{name} 未满足 1 位二值 TIFF、CCITT Group 4")
    low, high = image.convert("L").getextrema()
    if high == 0 or low >= 250 or image.getbbox() is None:
        print("  复查：图像全空、全黑或接近全白。")
    return image.size, sha256(image.convert("RGBA").tobytes()).digest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--format", choices=("PNG", "JPEG", "TIFF"), help="混合包中按扩展名选一组")
    parser.add_argument("--count", type=int, help="所选格式的预期文件数")
    parser.add_argument("--dpi", type=float, help="预期的横向和纵向 DPI")
    parser.add_argument("--uniform", action="store_true", help="要求相同像素画布")
    parser.add_argument("--group4", action="store_true", help="要求 1 位 Group 4 压缩 TIFF")
    args = parser.parse_args()
    if args.group4 and args.format not in (None, "TIFF"):
        parser.error("--group4 用于 TIFF")
    if args.dpi is not None and args.dpi <= 0:
        parser.error("--dpi 须为正数")

    failures = []
    sizes = Counter()
    pixels = {}
    with ExitStack() as stack:
        source = args.source
        if not source.exists():
            parser.error("找不到指定文件或目录")
        if source.is_file() and source.suffix.lower() == ".zip":
            archive = stack.enter_context(ZipFile(source))
            files = [(item.filename, item) for item in archive.infolist() if not item.is_dir()]
        elif source.is_dir():
            archive = None
            files = [(path.relative_to(source).as_posix(), path)
                     for path in sorted(source.rglob("*")) if path.is_file()]
        else:
            archive = None
            files = [(source.name, source)]
        selected = []
        for name, item in files:
            kind = FORMATS.get(Path(name).suffix.lower())
            if kind and (not args.format or args.format == kind):
                selected.append((name, item))
            else:
                print("本组未检查：", name)
        if not selected:
            failures.append("没有找到指定图像")
        if args.count is not None and len(selected) != args.count:
            failures.append(f"要求 {args.count} 张，找到 {len(selected)} 张")
        names = Counter(name.casefold() for name, _ in selected)
        for name, count in names.items():
            if count > 1:
                failures.append(f"同路径重名：{name}")
        for name, item in selected:
            try:
                with (archive.open(item) if archive else item.open("rb")) as stream:
                    with Image.open(stream) as image:
                        size, digest = inspect_image(image, name, args, failures)
            except (OSError, ValueError, SyntaxError, BadZipFile, RuntimeError) as exc:
                failures.append(f"{name} 无法完整读回：{exc}")
                continue
            sizes[size] += 1
            key = (size, digest)
            if key in pixels:
                print(f"  复查：{pixels[key]} 与 {name} 像素相同，核对镜像对称性及图名。")
            pixels[key] = name
    print(f"读回 {sum(sizes.values())} 张，共 {len(sizes)} 种像素画布。")
    if args.uniform and len(sizes) > 1:
        failures.append("要求统一画布，实测像素尺寸不同")
    for failure in failures:
        print("未满足：", failure)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
