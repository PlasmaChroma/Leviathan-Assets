# Bathyal cyan glow button

Complete raster asset bundle for the cyan ACTIVE button on the left-hand Temper Bathyal concept. The artwork preserves the soft sea-glass illumination, warm silver concentric bezel, dark gasket, and upper-left reflection.

## Start here

- **For Rack:** copy `res/BathyalGlowButton/` into your plugin's `res/` folder. Start with the 256 px textures and `integration/BathyalGlowButton.hpp`.
- **For a basic image widget:** use the four finished sprites in `res/BathyalGlowButton/256/states/`.
- **For previews:** see `previews/bathyal-button-contact-sheet.png` and `previews/bathyal-button-press-preview.gif`.
- **For a coding handoff:** use `integration/RACK_INTEGRATION.md` and `manifest.json`.

## What is included

The bundle contains **48 runtime PNG assets** across four square canvas sizes: **64, 128, 256, and 512 px**. Each resolution contains seven registered layers, four finished state sprites, and one four-cell horizontal atlas.

| Item | Role |
| --- | --- |
| `layers/socket.png` | Fixed dark backing behind the glass |
| `layers/bezel.png` | Shared silver housing, gasket and soft contact shadow; transparent central aperture |
| `layers/lens-off.png` | Dark smoky teal glass, released |
| `layers/lens-on.png` | Illuminated cyan glass, released |
| `layers/lens-off-pressed.png` | Dark glass with mechanical depression and upper inset shadow |
| `layers/lens-on-pressed.png` | Illuminated glass with the same mechanical depression |
| `layers/glow.png` | Optional faint outer halo; use sparingly |
| `states/off-up.png` | Complete off/released button |
| `states/on-up.png` | Complete on/released button |
| `states/off-down.png` | Complete off/pressed button |
| `states/on-down.png` | Complete on/pressed button |
| `states-horizontal.png` | Four complete sprites, in the order shown above |

The atlas order is always **off-up, on-up, off-down, on-down**. Each cell is exactly the corresponding square canvas size. The images use RGBA8 with straight alpha and transparent padding. Panel labels are not baked in.

## Size and alignment

All layers share center `(0.5, 0.5)` on the same square canvas. The outer mechanical bezel occupies **72%** of the canvas width; the glass occupies **45%**. All four lens layers have exactly the same alpha footprint, enabling smooth interpolation without a shifting edge.

The example widget starts with an **8 mm outer bezel**, an adjustable visual estimate from the concept. This produces an 11.11 mm padded canvas and a 5 mm lens. Change the bezel size to suit the panel; the hit area follows the mechanical diameter rather than the full transparent padding.

The 512 px files are production masters assembled from the supplied larger source artwork. The other sizes are alpha-aware reductions. The original source rasters are retained in `source/`; the derived pressed states use the same lens material as the released states to avoid texture jumps.

## Press animation

**Illumination and mechanical depression are independent axes.** A latched ACTIVE control can be lit while released, lit while pressed, dark while released, or dark while pressed. Do not use the pressed appearance as the on/off state.

The silver bezel and socket stay fixed. Only the glass receives a shallow inward movement, a slightly reduced highlight and a stronger upper inner shadow. Those effects are already authored inside the pressed lens textures. **Do not add another scaling or translation to them.**

The included widget interpolates between the released and pressed cap textures with:

- 65 ms press transition;
- 120 ms release transition;
- 75 ms minimum visual hold for very fast clicks.

The minimum visual hold does not extend or delay the parameter's actual value. The GIF deliberately demonstrates the action more slowly than the production widget.

For another renderer, blend the cap colors as `(1 - press) * released + press * depressed`, while retaining the common alpha mask. Composite the cap with the unchanged housing. `manifest.json` records all geometry and animation parameters.

## Light and dark Rack rooms

The example draws the socket, unlit glass and housing in the ordinary pass, then the lit lens and optional halo in the self-illuminating pass. The optional halo follows Rack's halo preference; nearly all of the visible light comes from the glass itself.

The header derives from the native Rack switch class, preserving native parameter interactions. It can follow the parameter for illumination or use an existing module light. Toggle and momentary variants are supplied. See the integration guide for binding examples and official API references.

## Rebuild or adjust

The existing PNG files are ready to use; rebuilding is optional. To adjust the mechanical effect or export sizes, edit `tools/build_assets.py`, then run:

```bash
python3 tools/build_assets.py
```

The script requires Python, Pillow, NumPy and SciPy. It uses the included source images and needs no network or image-generation service. It rectifies the source's slight oval perspective, extracts the aligned material layers, creates the press appearance, and exports the previews and validation data.

## Validation and scope

- All layer dimensions and lens alpha masks checked.
- Fixed metal verified between released and pressed states, allowing the finite downsampling filter around the lens edge.
- All exported transparent pixels have zero RGB, and resampling is performed with premultiplied color to avoid dark fringes.
- Artwork inspected at 24–96 px outer-bezel diameters and on dark and light backdrops.
- Integration header passed a C++11 syntax check against official Rack SDK 2.6.6. See `integration/VALIDATION.md`.

The widget has not been linked into Temper or run inside Rack in this workspace. The assets and source are the handoff; the existing module still supplies the parameter ID, position and any effective-active-status light.

This is a high-resolution reconstruction from the supplied concept image. It is not a crop enlarged from the tiny original button. The rim is slightly broader and flatter than in that source image; the sea-glass material and concentric metal treatment remain consistent with the Bathyal direction.
