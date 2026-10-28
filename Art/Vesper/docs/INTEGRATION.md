# VESPER — Leviathan Pro panel integration

## Scope

This 20 HP panel and UI adapter binds the redesigned control surface and both audio inputs to the existing stereo effect. It uses the existing Leviathan control implementations and leaves the processor, control laws, serialization IDs and parameter ranges in the owning module. `VesperPanel.hpp` does not replace those engine definitions.

Reference control implementation: [PlasmaChroma/Leviathan-Rack2](https://github.com/PlasmaChroma/Leviathan-Rack2), commit `a4f029f5cb8f50b37b685124f5c90aab9e0952a7`. Existing control assets and source retain their original authorship and notices; use the host project's existing copies.

## Install

1. Put `VesperPanel.hpp`, `VesperEchoField.hpp`, and generated `VesperLayout.hpp` in `src/vesper/`. Their relative includes assume that `src/common/visual/VisualAssets.hpp` is already present. The layout JSON is the geometry source; regenerate the layout header after moving controls.
2. Copy the finished background and label assets into `res/vesper/` with exactly these names:
   - `Vesper-dark-4x.png`
   - `Vesper-light-4x.png`
   - `Vesper-labels-dark.svg`
   - `Vesper-labels-light.svg`
3. Construct the UI from the existing module widget after `setModule(module)`. Supply the host's actual left and right audio input IDs through the required `AudioInputIds` argument. Provide a module-owned `EchoTelemetry` when its publisher is wired to actual processing state.

```cpp
#include "VesperPanel.hpp"

// existingLeftInputId and existingRightInputId are the two actual input
// constants already defined by the host stereo module. Their names are
// deliberately not assumed by this reusable adapter.
template <typename HostModule>
vesper_ui::VesperEchoField* bindVesperUi(
    rack::app::ModuleWidget* widget,
    HostModule* module,
    int existingLeftInputId,
    int existingRightInputId) {
    widget->setModule(module);
    return vesper_ui::installVesperPanel<HostModule>(
        widget, module,
        vesper_ui::AudioInputIds(existingLeftInputId, existingRightInputId),
        module ? &module->echoTelemetry : nullptr);
}
```

Call the installer directly inside the existing module widget, or use the example helper above with the host's actual input constants. The two required IDs are independent of the visual anchor names `AUDIO_L_INPUT` and `AUDIO_R_INPUT`. The adapter has no default right-channel ID and never aliases the new jack to the left input.

If a telemetry publisher is not connected yet, omit the optional fourth installer argument. The chamber displays a static boundary with no fabricated audio activity. A null engine pointer, as used in Rack's browser, always receives null telemetry and disables demo animation; the actual left and right enum values must still be supplied for constructing its port widgets.

Before constructing any widgets, the adapter checks all **twelve input bindings** for negative or duplicate IDs and, for a real module instance, checks them against `module->inputs.size()`. Invalid bindings produce a Rack log warning and return `nullptr` without partially installing a panel. Browser instances retain the sign and uniqueness checks; a null module cannot supply an input-array bound.

The module class must expose the functional enum names used by the other controls. If those names differ, adapt the UI references to the existing enum values. Retain the stereo processor's actual input enumeration and patch serialization. The adapter does not call `configParam`, `configInput`, `configOutput` or alter any DSP state.

## Stereo input binding

Both violet audio jacks connect to the existing stereo implementation through `AudioInputIds`. The right jack is an additional physical connection in this panel revision, not a guessed new private enum or a second widget pointing at the left input. The panel exposes **12 inputs and 3 outputs, 15 ports in total**.

**Suggested L/Mono convention:** when only L is patched, the host may normalize the unpatched R input to L; with both patched, it should use their independent channels. This is a proposed panel convention, not a claim about the private processor's current normalization. Check its actual handling of L-only, R-only, stereo, dry/wet and bypass before finalizing the L/Mono label or changing behavior. Preserve existing gain and stereo operation during this panel integration.

For the echo display, bind `inputLeftRms01` and `inputRightRms01` to independent input energy measurements **after the host's actual normalization and input-level stage**. Do not infer a mono sum or duplicate one channel merely because the panel has an L/Mono label. Left/right wet measurements remain independent and are taken before dry/wet mixing. `docs/ANIMATION.md` defines the publisher interface.

## Actual control assets

| Controls | Existing widget | Standard body size |
| --- | --- | --- |
| Size, Decay | `LeviathanHaloKnob2` | 46 × 46 px |
| Pre-delay, Speed, Depth, Tilt, Absorb, Level, Mix | `Eclipse2Knob` | 34 × 34 px |
| Four CV amounts | `BipolarDarkTinyClockworkGearKnob` | 24 × 24 px |
| Reverse | `GoldButton` | 24 × 24 px, momentary |
| Inputs | `Magitek2InputJack` | 24.5 × 24.5 px |
| Outputs | `Magitek2OutputJack` | 24.5 × 24.5 px |
| Optional corner screws | `CyanOrbScrew` | 15 × 15 px |

The original `res/icon/Leviathan_Logo.png` is drawn through the same cached raster helper inside `layout::brandingLogo()`, preserving its original 697:119 aspect ratio. Use the host project's existing image. This generated rectangle supplies the runtime wordmark's placement from the same geometry source as the assembly previews; the adjacent PRO label remains in the outlined text asset.

The adapter calls `setProgressRingBipolar(true)` for Depth and Tilt. The four CV-amount widgets are bipolar by construction. Reverse remains a momentary button; the DSP supplies its effective state through `REVERSE_LIGHT`.

Do not shrink these controls by changing only `box.size`: the layered assets and cached renderers also carry geometry. This layout uses their native dimensions. The port shadow images extend 4 px around the logical body; the provided placement allows for that bleed.

## Layer order and rendering

1. Opaque backing and one visible authored raster finish.
2. `VesperEchoField` in the chamber opening specified by `layout::echoField()`; this revision uses top-left **(84, 38)** and size **132 × 66 px**.
3. Standard controls, ports, lights, optional screws and the original Leviathan wordmark.
4. Outlined SVG text and markings.

The panel is **300 × 380 Rack px**, or **101.6 × 128.693333333 Rack mm**. All control, port, light, screw and chamber positions come from the generated layout header; the adapter does not maintain a duplicate control-position table. The background images must preserve the 300:380 aspect ratio. The 4× versions are 1200 × 1520 pixels. Speed's indicator is cyan; Reverse and the envelope-output indicator are amber. The current manifest carries the precise light and label clearances.

Raster drawing uses `visual_assets::createAspectFitRasterImageWidget`, which supplies framebuffer caching, mipmaps and the repository's graphics-context lifecycle handling. Labels use `visual_assets::createPanelLabelsWidget`. The adapter stores no raw NanoVG image handles and performs no texture creation from the audio thread.

`settings::preferDarkPanels` chooses the matching background, vector labels and chamber palette. Both finishes use the same controls and geometry. These are authored material finishes; full recoloring by Leviathan's separate Theme module is not claimed.

Keep dynamic pointers, LEDs, pressed states and progress rings out of the raster artwork. The real widgets continue to render their standard hover behavior and respond to Rack's halo-brightness setting. Static bundle previews approximate the live visual state.

## Processor semantics to retain

- Mix's tooltip should explain its CV-attenuation role when Mix CV is patched if the processor retains that behavior.
- Depth and Tilt use centered scales; Depth's center is not an ordinary zero-to-full amount mapping.
- Speed and Pre-delay preserve the existing external-clock behavior.
- The energy envelope is an output, with the cyan output-port treatment.
- The Reverse light follows effective DSP state rather than the mechanical pressed state of `GoldButton`.
- No additional parameters or hidden attenuverters are introduced by this design.

## Integration checks

The revised stereo installer template passed a **C++11 syntax-only compilation with no diagnostics**, using actual Rack SDK headers, the referenced Leviathan control declarations, the regenerated layout and the accompanying stereo `VesperEchoField.hpp`. The fixture used host audio enum names different from the panel's `AUDIO_L_INPUT`/`AUDIO_R_INPUT` anchors and instantiated both module-present and null-module browser calls. This checks the explicit binding interface without assuming private processor enum names. A complete plugin link and live Rack/DAW session remain target-project integration checks.

- Confirm all **14 parameters, 12 inputs, 3 outputs and 3 light IDs** match the owning module's existing enumerations, including the explicitly supplied audio IDs.
- Patch distinct left/right signals and check the physical jacks bind to the existing effect's correct channels; also verify L-only, R-only, unpatched, dry/wet and bypass behavior.
- Open the module browser: the panel must fit 20 HP and show no unsolicited demo animation.
- Switch Rack's dark-panel preference and verify background, outlined labels and chamber palette change together.
- Confirm knob dragging, bipolar center rings, Reverse pressing and all input/output cables work at 100% zoom.
- Reopen the Rack Pro/DAW window to exercise existing graphics-context recovery.
- Build and link the full target plugin using the project's normal Rack SDK. A syntax-only header check does not substitute for an in-Rack or DAW test.

For later edits, update layout/Vesper-layout.json and run scripts/build_assets.py to regenerate label outlines, the CSV and the layout header. The editable SVGs are convenience exports, not a second geometry authority. If adopting Leviathan's SVG component-anchor workflow, follow the repository's split-label generation and anchor-atlas rebuild rules. The reference repository was not changed or committed for this bundle.
