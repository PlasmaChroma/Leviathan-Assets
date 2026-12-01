# Leviathan / Bathyal dragon

A reusable marine-dragon mark drawn as native vector paths, following the small footer emblem in the Sil Bathyal concept renders.

## Files

| File | Treatment | Intended use |
| --- | --- | --- |
| `leviathan-bathyal-dragon.svg` | Engraved, pale sea glass | Larger marks on dark panels |
| `leviathan-bathyal-dragon-dark.svg` | Engraved, dark marine ink | Larger marks on light panels |
| `leviathan-bathyal-dragon-compact.svg` | Compact, pale sea glass | Small footers on dark panels |
| `leviathan-bathyal-dragon-compact-dark.svg` | Compact, dark marine ink | Small footers on light panels |
| `bathyal-dragon-preview.png` | Visual reference | Color treatments and rendered size samples |

The engraved version uses a continuous negative ribbon along the neck, body, and tail. The compact version gives more weight to the body and simplifies the cheek and crest. Both have the same canvas and placement, so they can be exchanged without moving the element.

## Sizing and placement

- Canvas: `viewBox="0 0 216 368"`.
- Preserve the aspect ratio. Width is approximately 0.587 times height.
- For a small footer, start with the compact variant at 32–40 px high at the intended viewing scale. At 32 px high its SVG box is about 18.8 px wide.
- The engraved version is best appreciated around 48 px high or larger.
- Twenty-four pixels is usable as a small brand accent; 20 px sacrifices most of the facial detail.
- Keep a little space between the mark and any adjacent wordmark. The SVG canvas already contains a small clear margin.

These sizing suggestions are based on the included Inkscape-rendered previews. Judge the final placement in the host application at its normal viewing scale.

## Recoloring

Each SVG has one editable `fill` attribute on the outer group:

```xml
<g fill="#B8D7DA" fill-rule="evenodd">
```

Replace that hex value to recolor the entire mark. The supplied pale sea-glass color is `#B8D7DA`; dark marine ink is `#163D49`.

The background and internal details are transparent. There is no backdrop rectangle to remove.

## Construction

The files contain filled Bezier paths with explicit colors and an even-odd fill rule. They use no text objects, fonts, CSS, strokes, gradients, filters, masks, clipping paths, linked assets, or embedded raster images. They are intended to be easy to place in panel SVGs or load as separate artwork.

The mark is a clean vector interpretation of the Bathyal concept direction, rather than a pixel trace of the generated render. The original artwork geometry is included directly in every SVG; no build script is required to edit or reuse it.
