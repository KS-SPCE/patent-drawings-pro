"""Read-only checks for white-background patent drawings. Requires pypdfium2 5.13+ and Pillow."""

import argparse
from contextlib import ExitStack, closing
import ctypes
from itertools import combinations
from pathlib import Path
import re

import pypdfium2 as pdf
import pypdfium2.raw as raw
from PIL import ImageChops


DPI = 288
MM_PER_PIXEL = 25.4 / DPI
NUMBER = re.compile(r"\d+[a-zA-Z′'’]*")


def paper_box(box):
    return tuple(round(value * MM_PER_PIXEL, 2) for value in box)


def extent(image):
    # Ignore near-white anti-aliasing around a hairline.
    return image.convert("L").point(lambda value: 255 if value < 235 else 0).getbbox()


def render(page):
    with closing(page.render(scale=DPI / 72)) as bitmap:
        return bitmap.to_pil().convert("RGB")


def compare_page(previous, number, image):
    if number > len(previous):
        return "新增页"
    with closing(previous[number - 1]) as old:
        old_image = render(old)
    if old_image.size != image.size:
        return "页面尺寸改变"
    changed = ImageChops.difference(old_image, image).getbbox()
    if changed:
        return f"差异外框 mm {paper_box(changed)}"
    return None


def text_and_geometry(page):
    """Hide text only in memory. Restore even a shared Form before reading the next page."""
    labels = []
    active_text = []
    path_count = image_count = 0
    nested = False
    with closing(page.get_textpage()) as textpage:
        for obj in page.get_objects(textpage=textpage):
            if obj.type == raw.FPDF_PAGEOBJ_PATH:
                path_count += 1
            elif obj.type == raw.FPDF_PAGEOBJ_IMAGE:
                image_count += 1
            elif obj.type == raw.FPDF_PAGEOBJ_TEXT:
                active = raw.FPDF_BOOL()
                if not raw.FPDFPageObj_GetIsActive(obj, ctypes.byref(active)):
                    raise RuntimeError("无法读取文字对象状态")
                if active.value:
                    active_text.append(obj)
                    value = obj.extract().strip()
                    if value:
                        # Form-local bounds cannot be used as page coordinates.
                        nested |= obj.level > 0
                        labels.append((value, None if obj.level else obj.get_bounds()))

    try:
        for obj in active_text:
            if not raw.FPDFPageObj_SetIsActive(obj, 0):
                raise RuntimeError("无法分离文字与图线")
        with closing(page.render(scale=DPI / 72, grayscale=True)) as bitmap:
            converter = bitmap.get_posconv(page)
            geometry = bitmap.to_pil().copy()
            boxes = []
            for value, bounds in labels:
                if bounds:
                    start = converter.to_bitmap(*bounds[:2])
                    end = converter.to_bitmap(*bounds[2:])
                    left, right = sorted((start[0], end[0]))
                    top, bottom = sorted((start[1], end[1]))
                    boxes.append((value, (left, top, right, bottom)))
    finally:
        for obj in active_text:
            if not raw.FPDFPageObj_SetIsActive(obj, 1):
                raise RuntimeError("无法恢复内存中的文字状态")
    text_summary = " | ".join(value for value, _ in labels) or "无可提取文字"
    print(f"  路径 {path_count}，位图 {image_count}，文字对象 {text_summary}")
    if nested:
        print("  复查：嵌套表单内的字框需目视检查。")
    return labels, boxes, geometry, path_count


def check_boxes(boxes, geometry):
    for value, box in boxes:
        left, top, right, bottom = box
        if left < 0 or top < 0 or right > geometry.width or bottom > geometry.height:
            print(f"  复查：文字 {value} 超出页面，位置 mm {paper_box(box)}")
        elif right > left and bottom > top and geometry.crop(box).getextrema()[0] < 160:
            print(f"  复查：文字 {value} 框内有深色图形，位置 mm {paper_box(box)}")
    for (a, box_a), (b, box_b) in combinations(boxes, 2):
        dx = min(box_a[2], box_b[2]) - max(box_a[0], box_b[0])
        dy = min(box_a[3], box_b[3]) - max(box_a[1], box_b[1])
        height = min(box_a[3] - box_a[1], box_b[3] - box_b[1])
        if dx > 0 and dy > 0:
            print(f"  复查：{a} 与 {b} 字框相叠，前者位置 mm {paper_box(box_a)}")
        elif dy > height / 2 and -dx < height / 3 and NUMBER.fullmatch(a) and NUMBER.fullmatch(b):
            print(f"  复查：相邻数字 {a} 与 {b} 可能连读，前者位置 mm {paper_box(box_a)}")


def check_views(sizes, order, tolerance):
    if not all(page in sizes for page in order):
        print("无法比较六视图，存在空白图形或缺页。")
        return False
    front, back, left, right, top, bottom = [sizes[page] for page in order]
    dimensions = {
        "宽（主后俯仰）": [front[0], back[0], top[0], bottom[0]],
        "高（主后左右）": [front[1], back[1], left[1], right[1]],
        "深（左右俯仰）": [left[0], right[0], top[1], bottom[1]],
    }
    for axis, values in dimensions.items():
        spread = (max(values) - min(values)) * MM_PER_PIXEL
        print(axis, [round(v * MM_PER_PIXEL, 2) for v in values],
              f"极差 {spread:.2f} mm", "复查比例、方向和余线" if spread > tolerance else "")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--pages", type=int, help="要求的 PDF 页数")
    parser.add_argument("--numbered", action="store_true", help="每页应能提取独立数字标记")
    parser.add_argument("--paths", action="store_true", help="每页应有矢量路径")
    parser.add_argument("--before", type=Path, help="同一页序的底稿")
    parser.add_argument("--keep", type=int, nargs="+", default=[], help="必须与底稿渲染相同的页码")
    parser.add_argument("--six", type=int, nargs=6, help="按主、后、左、右、俯、仰顺序给出页码")
    parser.add_argument("--tolerance-mm", type=float, default=0.35, help="六视图纸面尺寸极差提示值")
    args = parser.parse_args()
    if args.keep and not args.before:
        parser.error("--keep 需要 --before")
    if args.six and len(set(args.six)) != 6:
        parser.error("--six 需要六个不同页码")
    if args.tolerance_mm < 0:
        parser.error("提示值须为非负数")

    failures = []
    sizes = {}
    with ExitStack() as stack:
        current = stack.enter_context(pdf.PdfDocument(args.file))
        previous = stack.enter_context(pdf.PdfDocument(args.before)) if args.before else None
        print(f"{args.file.name} 共 {len(current)} 页。坐标从左上起，纸面测量按 {DPI} DPI。")
        if args.pages is not None and len(current) != args.pages:
            failures.append(f"要求 {args.pages} 页，实际 {len(current)} 页")
        if any(i < 1 or i > len(current) for i in args.keep + (args.six or [])):
            parser.error("指定页码超出了当前 PDF 的范围")
        if previous is not None and len(previous) > len(current):
            print(f"复查：底稿比当前文件多 {len(previous) - len(current)} 页。")
        for number in range(1, len(current) + 1):
            with closing(current[number - 1]) as page:
                print(f"第 {number} 页，页面旋转 {page.get_rotation()}°")
                image = render(page)
                if previous is not None:
                    change = compare_page(previous, number, image)
                    print("  底稿对照", change or "渲染相同")
                    if number in args.keep and change:
                        failures.append(f"第 {number} 页要求保留，实际有差异")
                labels, boxes, geometry, paths = text_and_geometry(page)
                if args.numbered and not any(NUMBER.fullmatch(v) for v, _ in labels):
                    failures.append(f"第 {number} 页未提取到独立数字标记")
                if args.paths and not paths:
                    failures.append(f"第 {number} 页没有矢量路径")
                check_boxes(boxes, geometry)
                bounds = extent(geometry)
                if bounds:
                    x0, y0, x1, y1 = bounds
                    sizes[number] = (x1 - x0, y1 - y0)
                    if x0 == 0 or y0 == 0 or x1 == geometry.width or y1 == geometry.height:
                        print("  复查：图形触及页面边缘。")
                elif extent(image) is None:
                    failures.append(f"第 {number} 页渲染为空白或接近全白")
                else:
                    print("  复查：隐藏文字后未检测到图形。")
        if args.six and not check_views(sizes, args.six, args.tolerance_mm):
            failures.append("未完成六视图外框比较")
    for failure in failures:
        print("未满足：", failure)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
