"""Summarize visible image colors; these are appearance, not material colors."""
from pathlib import Path

import bpy
import numpy as np


def load_rgb(path):
    """Read PNG's stored RGB bytes in top-down order, without color transforms."""
    image = bpy.data.images.load(str(Path(path)), check_existing=False)
    try:
        if image.is_float:
            raise ValueError(f"{path}: appearance sampling needs an encoded RGB image")
        width, height = image.size
        pixels = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        # Blender exposes byte PNG channels as normalized encoded values, bottom-up.
        rgb = pixels.reshape(height, width, 4)[::-1, :, :3]
        return np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    finally:
        bpy.data.images.remove(image)


def _validate(rgb, mask):
    if not isinstance(rgb, np.ndarray) or rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3:
        raise ValueError("rgb must be an H×W×3 uint8 array")
    if not isinstance(mask, np.ndarray) or mask.dtype != np.bool_ or mask.shape != rgb.shape[:2]:
        raise ValueError("mask must be a boolean array matching the image")


def _hex_median(pixels):
    if not len(pixels):
        return None
    color = np.rint(np.median(pixels, axis=0)).astype(np.uint8)
    return '#{:02x}{:02x}{:02x}'.format(*map(int, color))


def summarize(rgb, bool_mask):
    """Return median sRGB colors in luminance thirds and seven top-down bands.

    Bands span the mask's bounding height. Empty groups are null. Luminance
    thirds are rank based so a flat-colored region remains well defined.
    """
    _validate(rgb, bool_mask)
    pixels = rgb[bool_mask]
    result = {"pixel_count": int(len(pixels)), "shadow": None, "mid": None,
              "highlight": None, "bands": [None] * 7}
    if not len(pixels):
        return result
    # Linear-light luminance ranks distinguish dark and bright visible regions.
    srgb = pixels.astype(np.float64) / 255
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    order = np.argsort(linear @ np.array([0.2126, 0.7152, 0.0722]), kind="stable")
    for key, group in zip(("shadow", "mid", "highlight"), np.array_split(order, 3)):
        result[key] = _hex_median(pixels[group])
    ys = np.nonzero(bool_mask)[0]
    band_index = np.minimum((ys - ys.min()) * 7 // (ys.max() - ys.min() + 1), 6)
    result["bands"] = [_hex_median(pixels[band_index == i]) for i in range(7)]
    return result


def _erode(mask):
    """Remove a one-pixel border including boundaries and holes."""
    padded = np.pad(mask, 1, constant_values=False)
    h, w = mask.shape
    result = np.ones_like(mask)
    for y in range(3):
        for x in range(3):
            result &= padded[y:y + h, x:x + w]
    return result


def compare_appearance(reference, candidate, reference_mask, candidate_mask, *, min_pixels=64, min_coverage=.20):
    """Compare palettes on common eroded interior; suppress unreliable colors.

    Coverage is common interior pixels divided by the smaller original mask.
    Input images and masks must share the same pixel coordinate system.
    """
    _validate(reference, reference_mask)
    _validate(candidate, candidate_mask)
    if reference.shape != candidate.shape:
        raise ValueError("images and masks must share the same dimensions")
    if not isinstance(min_pixels, int) or min_pixels < 1 or not 0 <= min_coverage <= 1:
        raise ValueError("min_pixels must be positive and min_coverage must be between 0 and 1")
    support = _erode(reference_mask) & _erode(candidate_mask)
    count = int(support.sum())
    smaller = min(int(reference_mask.sum()), int(candidate_mask.sum()))
    coverage = count / smaller if smaller else 0.0
    measurable = count >= min_pixels and coverage >= min_coverage
    return {"status": "measurable" if measurable else "insufficient_support",
            "support_pixels": count, "support_coverage": coverage,
            "reference": summarize(reference, support) if measurable else None,
            "candidate": summarize(candidate, support) if measurable else None}


def _lab(rgb):
    """Convert encoded sRGB bytes to CIE Lab with the D65 white point."""
    srgb = rgb.astype(np.float64) / 255.0
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    xyz = linear @ np.array([[0.4124564, 0.2126729, 0.0193339],
                             [0.3575761, 0.7151522, 0.1191920],
                             [0.1804375, 0.0721750, 0.9503041]])
    xyz /= np.array([0.95047, 1.0, 1.08883])
    delta = 6 / 29
    f = np.where(xyz > delta ** 3, np.cbrt(xyz), xyz / (3 * delta ** 2) + 4 / 29)
    return np.stack((116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]),
                     200 * (f[:, 1] - f[:, 2])), axis=1)


def compare_three(reference, before, after, reference_mask, before_mask, after_mask, *,
                  min_pixels=64, min_coverage=.20):
    """Compare all three images on exactly the same eroded three-mask support."""
    images = (reference, before, after)
    masks = (reference_mask, before_mask, after_mask)
    for image, mask in zip(images, masks):
        _validate(image, mask)
        if image.shape != reference.shape:
            raise ValueError("images and masks must share the same dimensions")
    if not isinstance(min_pixels, int) or min_pixels < 1 or not 0 <= min_coverage <= 1:
        raise ValueError("min_pixels must be positive and min_coverage must be between 0 and 1")
    support = _erode(reference_mask) & _erode(before_mask) & _erode(after_mask)
    count = int(support.sum())
    smaller = min(int(mask.sum()) for mask in masks)
    coverage = count / smaller if smaller else 0.0
    measurable = count >= min_pixels and coverage >= min_coverage
    result = {"status": "measurable" if measurable else "insufficient_support",
              "support_pixels": count, "support_coverage": coverage,
              "reference": None, "before": None, "after": None,
              "median_cie76": None, "direction": None}
    if measurable:
        for name, image in zip(("reference", "before", "after"), images):
            result[name] = summarize(image, support)
        ref_lab = _lab(reference[support])
        distances = [float(np.median(np.linalg.norm(_lab(image[support]) - ref_lab, axis=1)))
                     for image in (before, after)]
        result["median_cie76"] = dict(zip(("before", "after"), distances))
        result["direction"] = ("closer" if distances[1] < distances[0] else
                               "farther" if distances[1] > distances[0] else "unchanged")
    return result
