# Integration validation

## Completed

- Downloaded the official **Rack SDK 2.6.6, Linux x64** from the [VCV SDK archive](https://vcvrack.com/downloads/Rack-SDK-2.6.6-lin-x64.zip).
- Compiled a probe translation unit including `BathyalGlowButton.hpp`, instantiating both toggle and momentary classes, calling the asset-path helper, and changing the nominal bezel size.
- Ran `g++` with C++11, `ARCH_LIN`, `ARCH_X64`, both SDK include directories, `-Wall -Wextra -Wno-unused-parameter`, and `-fsyntax-only`.
- Result: **exit 0, no diagnostic output**.
- Checked the source-over interpolation coefficients at 25 illumination/press combinations, including zero and full endpoints. The weights match the desired blend within floating-point tolerance for the common opaque lens footprint.
- Reviewed native Rack `Switch`, `ParamWidget`, `LightWidget`, `Widget`, and image-cache code for event delegation, mapping indicators, light-layer placement, halo settings, and graphics-context lifetime.

SDK archive SHA-256:

```text
420da2452def7b195f98e3a0650c35f1e0f058a98a71840b4347d3d203618532
```

The SDK and probe are temporary validation inputs and are not redistributed in this asset bundle.

## Remaining host integration

This is a **syntax-checked widget example**, not a built plugin. It has not been linked into Temper, launched in Rack, or tested in Rack Pro. The source art and PNG geometry are validated separately by the bundle's asset checks.

When integrating, verify the parameter ID and optional light ID, the normal-size appearance and zoom behavior, click/drag/release, undo and context-menu selection, low room brightness, and editor close/reopen behavior. These checks exercise the actual module binding and graphics host that an asset-only workspace cannot reproduce.
