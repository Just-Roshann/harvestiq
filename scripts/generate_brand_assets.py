"""Generate derived HARVESTIQ brand assets from the approved uploaded logo image.

Preserves the exact visual identity of the supplied logo by cropping, removing the
uniform off-white background via smooth luminance/chroma alpha matting, and
creating light-background, dark-background, compact icon, and favicon versions.
"""
from pathlib import Path
import numpy as np
from PIL import Image

SOURCE_PATH = Path(
    r"C:/Users/HP/.gemini/antigravity/brain/c3cc2c7f-07f3-4dd6-a874-4de11d5f7d01/.user_uploaded/media_1798307245971_7d8e58b8.jpg"
)
OUT_DIR = Path(__file__).resolve().parent.parent / "frontend" / "public" / "brand"
BACKEND_ASSETS_DIR = Path(__file__).resolve().parent.parent / "backend" / "assets"


def remove_light_bg(img: Image.Image) -> Image.Image:
    """Convert uniform warm off-white background to transparent alpha cleanly."""
    rgba = np.array(img.convert("RGBA"), dtype=np.float32)
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]

    # Sample corners to estimate background color
    corners = np.concatenate(
        [
            rgba[:20, :20, :3].reshape(-1, 3),
            rgba[:20, -20:, :3].reshape(-1, 3),
            rgba[-20:, :20, :3].reshape(-1, 3),
            rgba[-20:, -20:, :3].reshape(-1, 3),
        ],
        axis=0,
    )
    bg = np.median(corners, axis=0)
    dist = np.sqrt(((rgba[..., :3] - bg) ** 2).sum(axis=-1))

    # Smooth feathering for anti-aliased edges
    low, high = 16.0, 52.0
    alpha = np.clip((dist - low) / (high - low), 0.0, 1.0) * 255.0

    # Slight un-premultiplication to remove white halo on edge pixels
    a_norm = np.clip(alpha / 255.0, 0.05, 1.0)
    out = rgba.copy()
    for ch in range(3):
        unmixed = (rgba[..., ch] - (1.0 - a_norm) * bg[ch]) / a_norm
        out[..., ch] = np.where(alpha < 245, np.clip(unmixed, 0, 255), rgba[..., ch])
    out[..., 3] = alpha
    return Image.fromarray(out.astype(np.uint8), mode="RGBA")


def recolor_for_dark_bg(transparent: Image.Image) -> Image.Image:
    """Smoothly recolor dark forest ink to warm ivory for #14231E backgrounds with zero edge halo."""
    arr = np.array(transparent, dtype=np.float32)
    r, g, b, a = arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3]

    # Hue/saturation heuristics to protect gold sun and olive/sage elements
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = np.where(max_c > 1, (max_c - min_c) / max_c, 0.0)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Gold sun: warm high red, low blue
    is_gold = (r > g * 1.12) & (r > b * 1.5) & (lum > 110)
    # Olive/sage: green dominant and brighter than dark forest
    is_olive = (~is_gold) & (g > r * 1.06) & (g > b * 1.25) & (g > 72)

    # Smooth mask for dark forest ink + neutral grey divider + AA fringes
    ink_strength = np.clip((1.0 - np.where(is_olive | is_gold, 1.0, 0.0)), 0.0, 1.0)
    # Continuous transition into ivory so anti-aliased edges stay silky smooth
    out = arr.copy()
    target_r, target_g, target_b = 242.0, 239.0, 230.0
    t = ink_strength * np.clip((205.0 - lum) / 145.0, 0.0, 1.0)
    # Divider line gets slightly softer muted sage-ivory
    is_divider = (~is_gold) & (~is_olive) & (sat < 0.18) & (lum >= 115) & (lum <= 215)
    out[..., 0] = np.where(ink_strength > 0.5, r * (1.0 - t) + target_r * t, r)
    out[..., 1] = np.where(ink_strength > 0.5, g * (1.0 - t) + target_g * t, g)
    out[..., 2] = np.where(ink_strength > 0.5, b * (1.0 - t) + target_b * t, b)
    # Replace all non-colored pixels cleanly with ivory (anti-aliased via alpha channel)
    non_color = (~is_gold) & (~is_olive) & (~is_divider) & (a > 0)
    out[non_color, 0] = target_r
    out[non_color, 1] = target_g
    out[non_color, 2] = target_b
    out[is_divider, 0] = 152.0
    out[is_divider, 1] = 166.0
    out[is_divider, 2] = 155.0

    # Slightly brighten olive for crisp contrast on #14231E
    out[is_olive, 0] = np.clip(r[is_olive] * 1.25 + 24, 0, 255)
    out[is_olive, 1] = np.clip(g[is_olive] * 1.22 + 30, 0, 255)
    out[is_olive, 2] = np.clip(b[is_olive] * 1.15 + 16, 0, 255)

    return Image.fromarray(out.astype(np.uint8), mode="RGBA")


def crop_to_content(img: Image.Image, pad: int = 16) -> Image.Image:
    alpha = np.array(img)[..., 3]
    ys, xs = np.where(alpha > 15)
    y0, y1 = max(0, int(ys.min()) - pad), min(img.height, int(ys.max()) + pad)
    x0, x1 = max(0, int(xs.min()) - pad), min(img.width, int(xs.max()) + pad)
    return img.crop((x0, y0, x1, y1))


def find_icon_split_x(full_rgba: Image.Image) -> int:
    """Find the vertical divider column between the H monogram and the HarvestIQ wordmark."""
    arr = np.array(full_rgba)
    alpha = arr[..., 3] > 20
    # Scan between 15% and 40% width for a narrow column band (the thin vertical divider line) or empty gap
    w = full_rgba.width
    col_counts = alpha.sum(axis=0)
    start, end = int(w * 0.20), int(w * 0.36)
    # Find the rightmost completely empty column before the wordmark starts
    empty_cols = [x for x in range(start, end) if col_counts[x] == 0]
    # Look for the split right before the divider line so icon-only doesn't include divider
    # First run of empty columns after monogram
    first_empty = None
    for x in range(start, end):
        if col_counts[x] <= 2:
            first_empty = x
            break
    if first_empty is not None:
        return first_empty
    return int(w * 0.24)


def make_square(img: Image.Image, size: int = 512, pad_ratio: float = 0.12) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    inner = int(size * (1 - 2 * pad_ratio))
    scale = min(inner / img.width, inner / img.height)
    nw, nh = max(1, int(img.width * scale)), max(1, int(img.height * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(resized, ((size - nw) // 2, (size - nh) // 2), resized)
    return canvas


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    BACKEND_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    raw = Image.open(SOURCE_PATH).convert("RGB")
    raw.save(OUT_DIR / "harvestiq-logo-original.jpg", quality=95)

    transparent = remove_light_bg(raw)
    full_cropped = crop_to_content(transparent, pad=18)
    full_cropped.save(OUT_DIR / "harvestiq-logo-full.png")
    full_cropped.save(BACKEND_ASSETS_DIR / "harvestiq-logo-full.png")

    # Light warm-ivory backed crisp PNG (great for PDF / OG previews)
    light_bg = Image.new("RGBA", full_cropped.size, (250, 249, 245, 255))
    light_bg.alpha_composite(full_cropped)
    light_bg.convert("RGB").save(OUT_DIR / "harvestiq-logo-light.png")
    light_bg.convert("RGB").save(BACKEND_ASSETS_DIR / "harvestiq-logo-light.png")

    # Dark background variant
    dark_full = recolor_for_dark_bg(full_cropped)
    dark_full.save(OUT_DIR / "harvestiq-logo-dark.png")

    # Icon-only monogram crop
    split_x = find_icon_split_x(full_cropped)
    icon_raw = full_cropped.crop((0, 0, split_x, full_cropped.height))
    icon_cropped = crop_to_content(icon_raw, pad=10)
    icon_square = make_square(icon_cropped, size=512, pad_ratio=0.10)
    icon_square.save(OUT_DIR / "harvestiq-icon.png")
    icon_square.save(BACKEND_ASSETS_DIR / "harvestiq-icon.png")

    # Dark background icon
    icon_dark = make_square(recolor_for_dark_bg(icon_cropped), size=512, pad_ratio=0.10)
    icon_dark.save(OUT_DIR / "harvestiq-icon-dark.png")

    # Favicon / app icon (warm ivory rounded badge background with exact monogram)
    app_icon_bg = Image.new("RGBA", (512, 512), (247, 245, 239, 255))
    app_icon_bg.alpha_composite(make_square(icon_cropped, size=512, pad_ratio=0.14))
    app_icon_bg.save(OUT_DIR / "apple-icon.png")
    favicon = app_icon_bg.resize((64, 64), Image.Resampling.LANCZOS)
    favicon.save(OUT_DIR / "favicon.png")
    favicon.save(OUT_DIR / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])

    print(f"Generated brand assets in {OUT_DIR}")
    print(f"Full size: {full_cropped.size}, split_x: {split_x}, icon size: {icon_cropped.size}")


if __name__ == "__main__":
    main()
