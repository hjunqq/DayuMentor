import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw
import qrcode

_LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "dayu-logo.png"


def _is_finder_zone(r: int, c: int, n: int) -> bool:
    """含 7x7 定位眼及其 1 模块纯白分隔带。"""
    if r <= 7 and c <= 7:
        return True
    if r <= 7 and c >= n - 8:
        return True
    if r >= n - 8 and c <= 7:
        return True
    return False


def _draw_finder_eye(draw: ImageDraw.ImageDraw, x0: int, y0: int, cell: int) -> None:
    """绘制定制双环圆角定位眼：外深海藏青，中纯白镂空，内大禹院徽皇家蓝。"""
    draw.rounded_rectangle(
        [x0, y0, x0 + 7 * cell - 1, y0 + 7 * cell - 1],
        radius=int(cell * 1.65),
        fill="#082347",
    )
    draw.rounded_rectangle(
        [x0 + cell, y0 + cell, x0 + 6 * cell - 1, y0 + 6 * cell - 1],
        radius=int(cell * 1.10),
        fill="#FFFFFF",
    )
    draw.rounded_rectangle(
        [x0 + 2 * cell, y0 + 2 * cell, x0 + 5 * cell - 1, y0 + 5 * cell - 1],
        radius=int(cell * 0.72),
        fill="#13489D",
    )


def _build_navy_gradient(size: int) -> Image.Image:
    """构造垂直深海蓝渐变图层（#0B2E59 -> #0E3D7A -> #072042），保证与白底高对比度 > 11:1。"""
    stops = [
        (0.0, (11, 46, 89)),
        (0.5, (14, 61, 122)),
        (1.0, (7, 32, 66)),
    ]
    grad = Image.new("RGB", (1, size))
    px = grad.load()
    for y in range(size):
        t = y / max(1, size - 1)
        if t <= 0.5:
            u = t / 0.5
            c0, c1 = stops[0][1], stops[1][1]
        else:
            u = (t - 0.5) / 0.5
            c0, c1 = stops[1][1], stops[2][1]
        r = int(round(c0[0] + (c1[0] - c0[0]) * u))
        g = int(round(c0[1] + (c1[1] - c0[1]) * u))
        b = int(round(c0[2] + (c1[2] - c0[2]) * u))
        px[0, y] = (r, g, b)
    return grad.resize((size, size), Image.Resampling.NEAREST).convert("RGBA")


def generate_qr_png_bytes(url: str) -> bytes:
    """生成 1000x1000 超采样抗锯齿、深海蓝圆润连接码点、定制双环定位眼及中心镶金大禹院徽二维码 PNG。"""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=0,
    )
    qr.add_data(url)
    qr.make(fit=True)
    matrix = qr.get_matrix()
    n = len(matrix)

    quiet = 4
    cell = 44
    size = (n + 2 * quiet) * cell

    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    # 仅在 4 模块纯白静区最外缘绘制极细香槟金圆角双线框，绝不侵入静区
    margin = 14
    draw.rounded_rectangle(
        [margin, margin, size - 1 - margin, size - 1 - margin],
        radius=56,
        outline="#D6B775",
        width=5,
    )
    inner_margin = 26
    draw.rounded_rectangle(
        [inner_margin, inner_margin, size - 1 - inner_margin, size - 1 - inner_margin],
        radius=46,
        outline="#EDE0BE",
        width=2,
    )

    center = n // 2
    half_clear = max(3, int(round(n * 0.11)))

    def is_center_clear(r: int, c: int) -> bool:
        return abs(r - center) <= half_clear and abs(c - center) <= half_clear

    def is_data_dark(r: int, c: int) -> bool:
        if r < 0 or r >= n or c < 0 or c >= n:
            return False
        if _is_finder_zone(r, c, n) or is_center_clear(r, c):
            return False
        return bool(matrix[r][c])

    # 数据模块液态圆润绘制（通过蒙版合成垂直深海蓝渐变）
    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    pad = int(cell * 0.06)
    rad = int(cell * 0.34)

    for r in range(n):
        for c in range(n):
            if not is_data_dark(r, c):
                continue
            x0 = (quiet + c) * cell
            y0 = (quiet + r) * cell
            mdraw.rounded_rectangle(
                [x0 + pad, y0 + pad, x0 + cell - 1 - pad, y0 + cell - 1 - pad],
                radius=rad,
                fill=255,
            )
            # 若右侧同样是有效深色数据模块，绘制正交连接桥
            if is_data_dark(r, c + 1):
                mdraw.rectangle(
                    [x0 + cell // 2, y0 + pad, x0 + cell + cell // 2, y0 + cell - 1 - pad],
                    fill=255,
                )
            # 若下方同样是有效深色数据模块，绘制正交连接桥
            if is_data_dark(r + 1, c):
                mdraw.rectangle(
                    [x0 + pad, y0 + cell // 2, x0 + cell - 1 - pad, y0 + cell + cell // 2],
                    fill=255,
                )
            # 若 2x2 块全部为有效深色数据模块，填满交汇缝隙避免出现针眼白点
            if is_data_dark(r, c + 1) and is_data_dark(r + 1, c) and is_data_dark(r + 1, c + 1):
                mdraw.rectangle(
                    [x0 + cell // 2, y0 + cell // 2, x0 + cell + cell // 2, y0 + cell + cell // 2],
                    fill=255,
                )

    grad_layer = _build_navy_gradient(size)
    canvas.paste(grad_layer, (0, 0), mask)

    # 3 个定制双环圆角定位眼
    _draw_finder_eye(draw, quiet * cell, quiet * cell, cell)
    _draw_finder_eye(draw, (quiet + n - 7) * cell, quiet * cell, cell)
    _draw_finder_eye(draw, quiet * cell, (quiet + n - 7) * cell, cell)

    # 中心大禹院徽镶金徽章
    cx = cy = size // 2
    badge_size = int((2 * half_clear + 0.7) * cell)
    half_b = badge_size // 2

    # 外层纯白缓冲圆角底座
    draw.rounded_rectangle(
        [cx - half_b, cy - half_b, cx + half_b, cy + half_b],
        radius=int(badge_size * 0.24),
        fill="#FFFFFF",
    )

    # 内缩象牙白镶金徽章卡
    inset1 = int(cell * 0.20)
    b1 = half_b - inset1
    draw.rounded_rectangle(
        [cx - b1, cy - b1, cx + b1, cy + b1],
        radius=int((b1 * 2) * 0.22),
        fill="#FFFDF8",
        outline="#C9A661",
        width=5,
    )

    # 再内缩 9px 浅海蓝细内框
    b2 = b1 - 9
    draw.rounded_rectangle(
        [cx - b2, cy - b2, cx + b2, cy + b2],
        radius=int((b2 * 2) * 0.20),
        outline="#DCE5F2",
        width=2,
    )

    if _LOGO_PATH.exists():
        logo = Image.open(_LOGO_PATH).convert("RGBA")
        # 裁去多余透明边以保证院徽饱满居中
        bbox = logo.getbbox()
        if bbox:
            logo = logo.crop(bbox)
        target_h = int((b2 * 2) * 0.78)
        scale = target_h / max(1, logo.height)
        target_w = int(round(logo.width * scale))
        max_w = int((b2 * 2) * 0.78)
        if target_w > max_w:
            scale = max_w / max(1, logo.width)
            target_w = max_w
            target_h = int(round(logo.height * scale))
        logo_resized = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
        lx = cx - target_w // 2
        ly = cy - target_h // 2
        canvas.alpha_composite(logo_resized, (lx, ly))

    # LANCZOS 高质量缩放到 1000x1000 输出
    final_img = canvas.resize((1000, 1000), Image.Resampling.LANCZOS).convert("RGB")
    buf = io.BytesIO()
    final_img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def generate_qr_png_base64(url: str) -> str:
    encoded = base64.b64encode(generate_qr_png_bytes(url)).decode("ascii")
    return f"data:image/png;base64,{encoded}"
