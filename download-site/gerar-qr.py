#!/usr/bin/env python3
"""Gera o QR Code de instalação do Securitas e o cartaz de divulgação.

Saídas (todas em download-site/):
  qr.png              QR do APK direto, com a blindagem do app no centro.
                      É o arquivo usado pelas páginas de download.
  qr-instalacao.png   Cartaz A4 (1080x1527) com QR, nome, passos e link.
  qr.svg              Vetor do mesmo QR (para impressão em grande formato).

O QR aponta para o APK servido pelo site estático (securitas-download), então
escanear já baixa o arquivo — sem passo intermediário. Também copia o qr.png
para as páginas espelho (docs/download e backend/public/download).

Uso:  python3 gerar-qr.py
Requer: pip install qrcode pillow
"""
from __future__ import annotations

import shutil
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# --- Marca / paleta (mesma do ui/theme/Color.kt do app) ----------------------
BASE = Path(__file__).resolve().parent
APK_URL = "https://securitas-download.vercel.app/securitas-app-debug.apk"
SHORT_URL = "securitas-download.vercel.app"

BACKGROUND = (11, 14, 20)      # #0B0E14
SURFACE = (20, 25, 34)         # #141922
PRIMARY = (85, 168, 245)       # #55A8F5
SECONDARY = (34, 197, 94)      # #22C55E
TEXT = (244, 247, 251)         # #F4F7FB
TEXT_MUTED = (154, 164, 178)   # #9AA4B2
QR_INK = (8, 11, 16)           # quase preto, alto contraste

FONT_REGULAR = "/usr/share/fonts/TTF/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

LOGO_SRC = BASE / "logo.png"
MIRRORS = [
    BASE.parent / "docs" / "download" / "qr.png",
    BASE.parent / "backend" / "public" / "download" / "qr.png",
]
LOGO_MIRRORS = [
    BASE.parent / "docs" / "download" / "logo-shield.png",
    BASE.parent / "backend" / "public" / "download" / "logo-shield.png",
]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


def shield_without_background(source: Path) -> Image.Image:
    """Devolve a blindagem do app com o fundo escuro do PNG removido."""
    logo = Image.open(source).convert("RGBA")
    pixels = logo.load()
    width, height = logo.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            # O logo original é a blindagem azul sobre #232323.
            if abs(r - 0x23) < 22 and abs(g - 0x23) < 22 and abs(b - 0x23) < 22:
                pixels[x, y] = (r, g, b, 0)
            elif r < 12 and g < 12 and b < 12:
                pixels[x, y] = (r, g, b, 0)
    # Recorta o vazio para a blindagem ocupar todo o quadrado.
    bbox = logo.getbbox()
    return logo.crop(bbox) if bbox else logo


def build_qr(target_px: int = 1200) -> Image.Image:
    """QR com correção de erro alta (H) para aguentar o logo no centro."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, border=4)
    qr.add_data(APK_URL)
    qr.make(fit=True)
    total_modules = qr.modules_count + 2 * qr.border
    box = max(4, round(target_px / total_modules))  # módulos inteiros = nítido
    qr.box_size = box
    qr.border = 4
    img = qr.make_image(fill_color=QR_INK, back_color="white").convert("RGB")

    side = img.size[0]
    # Disco branco + blindagem no centro (~14% do lado): área pequena em
    # relação aos 30% de recuperação, então o QR continua legível.
    chip_d = int(side * 0.26)
    chip = Image.new("RGBA", (chip_d, chip_d), (0, 0, 0, 0))
    draw = ImageDraw.Draw(chip)
    draw.ellipse((0, 0, chip_d - 1, chip_d - 1), fill=(255, 255, 255, 255))
    shield = shield_without_background(LOGO_SRC)
    inner = int(chip_d * 0.62)
    shield.thumbnail((inner, inner), Image.LANCZOS)
    chip.alpha_composite(
        shield,
        ((chip_d - shield.width) // 2 + int(chip_d * 0.02),
         (chip_d - shield.height) // 2),
    )
    img = img.convert("RGBA")
    img.alpha_composite(chip, ((side - chip_d) // 2, (side - chip_d) // 2))
    return img.convert("RGB")


def build_svg() -> str:
    """Mesmo QR em vetor, com fundo branco e a blindagem no centro."""
    import base64
    import io
    import re

    from qrcode.image.svg import SvgPathImage

    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_H, box_size=10, border=4)
    qr.add_data(APK_URL)
    qr.make(fit=True)
    buffer = io.BytesIO()
    qr.make_image(image_factory=SvgPathImage).save(buffer)
    svg = buffer.getvalue().decode("utf-8")

    total = qr.modules_count + 2 * qr.border  # lado do viewBox em módulos
    chip_d = total * 0.26
    offset = (total - chip_d) / 2
    inner = chip_d * 0.62
    inner_offset = offset + (chip_d - inner) / 2

    shield = shield_without_background(LOGO_SRC)
    shield.thumbnail((512, 512), Image.LANCZOS)
    png = io.BytesIO()
    shield.save(png, format="PNG")
    encoded = base64.b64encode(png.getvalue()).decode("ascii")

    background = f'<rect width="{total}" height="{total}" fill="#ffffff"/>'
    chip = (
        f'<circle cx="{total / 2}" cy="{total / 2}" r="{chip_d / 2:.3f}" fill="#ffffff"/>'
        f'<image x="{inner_offset:.3f}" y="{inner_offset:.3f}" '
        f'width="{inner:.3f}" height="{inner:.3f}" '
        f'href="data:image/png;base64,{encoded}"/>'
    )
    # Fundo antes dos módulos, blindagem depois (por cima).
    svg = re.sub(r"(<svg[^>]*>)", lambda m: m.group(1) + background, svg, count=1)
    return svg.replace("</svg>", chip + "</svg>")


def vertical_gradient(size: tuple[int, int]) -> Image.Image:
    top, bottom = BACKGROUND, (17, 26, 38)
    width, height = size
    img = Image.new("RGB", size)
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / max(1, height - 1)
        draw.line(
            [(0, y), (width, y)],
            fill=tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)),
        )
    return img


def centered_text(
    draw: ImageDraw.ImageDraw,
    y: int,
    text: str,
    fnt: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int],
    width: int,
    spacing: int = 0,
) -> int:
    """Desenha o texto centralizado e devolve o y seguinte."""
    left, top, right, bottom = draw.textbbox((0, 0), text, font=fnt)
    draw.text(((width - (right - left)) // 2 - left, y - top), text, font=fnt, fill=fill)
    return y + (bottom - top) + spacing


def build_poster(qr_img: Image.Image) -> Image.Image:
    width, height = 1080, 1527
    poster = vertical_gradient((width, height))
    draw = ImageDraw.Draw(poster)

    # Halo azul suave no topo, atrás do logo.
    glow = Image.new("RGB", (width, height), (18, 52, 92))
    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).ellipse((width // 2 - 430, -430, width // 2 + 430, 430), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(90))
    poster = Image.composite(glow, poster, mask)
    draw = ImageDraw.Draw(poster)

    # Logo em disco branco.
    chip_d = 168
    chip_x = (width - chip_d) // 2
    draw.ellipse((chip_x, 74, chip_x + chip_d, 74 + chip_d), fill=(255, 255, 255))
    shield = shield_without_background(LOGO_SRC)
    shield.thumbnail((int(chip_d * 0.66), int(chip_d * 0.66)), Image.LANCZOS)
    poster.paste(
        shield,
        (chip_x + (chip_d - shield.width) // 2 + 3, 74 + (chip_d - shield.height) // 2),
        shield,
    )

    y = 74 + chip_d + 40
    y = centered_text(draw, y, "Securitas", font(90, bold=True), TEXT, width, 10)
    y = centered_text(
        draw, y, "Rastreamento e Segurança Veicular", font(31), TEXT_MUTED, width, 46
    )

    # Cartão branco com o QR.
    card_x, card_w = 90, width - 180
    card_top = y
    card_bottom = height - 132
    draw.rounded_rectangle(
        (card_x, card_top, card_x + card_w, card_bottom),
        radius=46,
        fill=(255, 255, 255),
    )

    qr_side = 700
    qr_y = card_top + 50
    poster.paste(qr_img.resize((qr_side, qr_side), Image.NEAREST), (
        (width - qr_side) // 2,
        qr_y,
    ))

    y = qr_y + qr_side + 42
    y = centered_text(
        draw, y, "Aponte a câmera do celular", font(35, bold=True), (12, 16, 24), width, 12
    )
    y = centered_text(
        draw,
        y,
        'Ao abrir o arquivo, permita "instalar apps desconhecidos"',
        font(23),
        (92, 104, 120),
        width,
        0,
    )

    # Rodapé fora do cartão.
    y = card_bottom + 34
    y = centered_text(draw, y, SHORT_URL, font(31, bold=True), PRIMARY, width, 10)
    centered_text(
        draw,
        y,
        "Android 8.0 ou superior   ·   25 MB   ·   versão 1.0 (debug)",
        font(22),
        TEXT_MUTED,
        width,
    )

    return poster


def main() -> None:
    qr_img = build_qr()
    qr_path = BASE / "qr.png"
    qr_img.save(qr_path, optimize=True)

    poster = build_poster(qr_img)
    poster_path = BASE / "qr-instalacao.png"
    poster.save(poster_path, optimize=True)

    # Versão vetorial (mesmo QR + blindagem) para impressão em grande formato.
    try:
        (BASE / "qr.svg").write_text(build_svg())
    except Exception as exc:  # pragma: no cover - opcional
        print(f"aviso: SVG não gerado ({exc})")

    # Blindagem solta (fundo transparente) para as páginas de download.
    shield = shield_without_background(LOGO_SRC)
    shield.thumbnail((512, 512), Image.LANCZOS)
    shield_path = BASE / "logo-shield.png"
    shield.save(shield_path, optimize=True)

    for mirror in MIRRORS:
        if mirror.parent.is_dir():
            shutil.copyfile(qr_path, mirror)
    for mirror in LOGO_MIRRORS:
        if mirror.parent.is_dir():
            shutil.copyfile(shield_path, mirror)

    print(f"QR ({qr_img.width}x{qr_img.height}) -> {APK_URL}")
    print(f"cartaz {poster.width}x{poster.height} -> {poster_path.name}")


if __name__ == "__main__":
    main()
