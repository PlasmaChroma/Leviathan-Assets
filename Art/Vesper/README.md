# VESPER — Leviathan Pro panel bundle

**An original 20 HP stereo reverb panel with a continuous sculpted surface, two authored material finishes, and a signal-driven echo-field visualization.** VESPER is a working product name. This is revision **0.3 — hybrid surface refinement**, dated **2026-10-28**.

Start with **preview/Vesper-comparison.png** for the assembled Obsidian and Pearl finishes, **preview/Vesper-design-evolution.png** for all three design stages, **preview/Vesper-interactive-preview.html** for the moving panel, and **docs/INTEGRATION.md** for the Rack handoff.

## What is included

| Location | Contents |
| --- | --- |
| res/vesper/ | Exact-ratio raster backgrounds at 1×, 2× and 4×; separate outlined dark/light label SVGs |
| res/icon/ | The selected, unchanged Leviathan control and branding assets used by the design |
| src/vesper/VesperPanel.hpp | Installer using the real existing Leviathan control classes and cached image helpers |
| src/vesper/VesperEchoField.hpp | Original NanoVG visualization, bounded motion state and lock-free audio-to-UI telemetry |
| src/vesper/VesperLayout.hpp | Generated center-coordinate anchors; no processor ID definitions |
| layout/Vesper-layout.json | Authoritative geometry, labels, display rectangle, widget choices and functional inventory |
| layout/Vesper-layout.csv | Human-readable control placement in Rack px and mm |
| source/ | Original generated material artwork, editable SVG exports, typography font, generation prompts and provenance |
| preview/ | Assembled panels, panel-only surfaces, normal-size views, placement map, comparison board, interactive preview and animation |
| docs/ | Design, integration, animation and validation notes |
| scripts/ | Rebuild tools, package validation and an executable pure-animation verification source |

The browser preview is a **visual demonstration with synthetic energy signals**. It does not process sound. The C++ widget is ready to consume actual effective controls and energy measurements after the processor publishes its telemetry.

## Design

The surface combines the first study's flowing simplicity with the second study's sense of layered construction. A continuous curved front skin surrounds a dominant oval display rim. Two small curved cutouts reveal restrained circuitry behind the face, adding depth while leaving broad, quiet surfaces around the controls. Cyan/violet accents and the two large Halo controls retain the Leviathan identity.

**Obsidian** uses deep blue-black graphite metal. **Pearl** uses pale satin titanium with the same curved surface geometry. Their label colors are authored separately for contrast. Both retain identical coordinates, standard controls, and a dark live display.

The functional relationships from revision 0.2 remain: Size and Decay each have a local vertical stack containing their main knob, CV amount, and CV input. Pre-delay and Reverse occupy the center with their associated jacks. Motion groups Speed with Clock and Speed CV, alongside the Depth control/amount/CV lane. Tone pairs Tilt's control/amount/CV lane with Absorb and its CV input. Mix CV remains directly above Mix.

A shared lower stereo I/O terrace places Level beside the stereo inputs, the energy-envelope output in the center, and stereo outputs beside Mix. Both stereo pairs have explicit L/Mono and R labels and a group caption. Inputs retain Leviathan's violet jacks; outputs retain its cyan jacks. The authentic narrow Leviathan wordmark signs the footer. All standard control sizes remain unchanged at the native 20 HP footprint.

The source ErbeVerb bundle supplied the **functional checklist only**. The stereo input pair exposes the host's existing stereo implementation. No original source-panel graphics, control artwork, branding, label geometry or control positions are reused.

## Revision 0.3 changes

- A continuous curved front skin and dominant oval rim restore the first study's flowing composition.
- Two restrained circuit cutouts and a shared stereo I/O terrace preserve a sense of layered construction.
- The material and label treatment changes; all 36 component positions and sizes, the display rectangle, and branding placement are retained from revision 0.2.
- The existing stereo adapter, source telemetry, wet-output visualization, and animation behavior are carried forward unchanged.

This is a surface revision. The 12-input/15-port inventory, explicit host L/R bindings, and local control/CV relationships remain the established stereo design.

## Geometry and control completeness

- 20 HP; 300 × 380 Rack pixels.
- 101.6 × 128.693333333 Rack mm at 75 px/in.
- 4× background size: 1200 × 1520 pixels.
- Echo display: top-left (84, 38), size 132 × 66 pixels.
- 13 rotary parameters and one momentary Reverse button.
- 12 inputs and three outputs: 15 ports in total.
- Three dynamic lights and four optional standard CyanOrb screws.
- 36 placed components including the lights and screws; the display is separate.
- Center-coordinate placement for controls; top-left placement for the display.

The 14-parameter inventory is complete. Depth, Tilt and all four CV amounts retain centered behavior. Reverse remains a momentary mechanical control with effective state supplied by the processor. The energy envelope remains an output. The adapter introduces no new DSP range or persistent engine ID.

## The animated echo field

The display gives reverb behavior an understandable visual form:

- Independent effective input L/R energy drives two subtly separated source indicators; measured onsets and combined channel power launch contours.
- Pre-delay postpones visible emissions by the effective delay in seconds.
- Size changes the chamber boundary and schematic propagation.
- Decay changes visible persistence.
- Reverse changes contour travel direction.
- Depth and Speed flex the paths.
- Wet left/right energy independently illuminate the cyan and violet halves.

This is a qualitative instrument display. It is not a measured room model, impulse response, frequency spectrum or RT60 meter. The processor's actual effective values, after CV and clock handling, should drive it.

The publisher supplies `inputLeftRms01` and `inputRightRms01` after the host's actual routing and Level stage. Combined activity uses the square root of mean channel power; it does not sum signed audio samples. RMS carries no phase or correlation information, so these source indicators show channel activity without claiming to measure stereo width. The host retains ownership of mono normalization and stereo DSP.

There are no default synthetic pulses during silence or in the module browser. Delayed emissions and real wet tails can still be shown. A reduced-motion mode uses static contours and smoothed energy. A stale publisher fades to a quiet state.

The UI has fixed pools, 30 Hz state updates, 12 active contours, 16 delayed packets and 64 points per contour. All geometry stays on the UI thread. The audio side publishes a small bounded set of lock-free atomic values at roughly 60–120 Hz.

## Reuse the existing Leviathan controls

The design uses the classes already present in the supplied free repository:

- LeviathanHaloKnob2 — 46 px, Size and Decay.
- Eclipse2Knob — 34 px, seven secondary controls.
- BipolarDarkTinyClockworkGearKnob — 24 px, four CV amounts.
- GoldButton — 24 px, Reverse.
- Magitek2InputJack and Magitek2OutputJack — 24.5 px body.
- CyanOrbScrew — 15 px widget.
- Leviathan_Logo.png — original footer signature.

The preview reconstructs the procedural knob rings and bezel effects; live Rack widgets remain authoritative for exact bloom, hover, shadows and interaction. All copied source assets are byte-identical to repository commit a4f029f5cb8f50b37b685124f5c90aab9e0952a7. See source/PROVENANCE.json.

Repository: https://github.com/PlasmaChroma/Leviathan-Rack2

## Integrate

Copy the res/vesper assets and the three src/vesper headers into the intended Leviathan Pro project. Reuse its existing res/icon assets and common widget infrastructure. The generic installer references the host module's existing enum names; adapt names when needed while preserving its serialized IDs.

Call `installVesperPanel` from the owning ModuleWidget with the required `AudioInputIds(existingLeftInputId, existingRightInputId)` argument. Those two values must be the real, distinct input IDs already present in the host stereo processor. The visual anchors `AUDIO_L_INPUT` and `AUDIO_R_INPUT` do not define or reorder the private processor's enums. The adapter checks all twelve input bindings for validity before installing widgets.

Bind a module-owned `EchoTelemetry` after adding the publisher to the DSP. The former scalar `inputRms01` publisher field has been replaced by `inputLeftRms01` and `inputRightRms01`; the wet L/R fields remain separate. If the publisher is absent, the panel and controls still work and the chamber remains quiet. Confirm the host's existing input-normalization behavior against the proposed L/Mono label during integration.

The adapter switches the material, labels and chamber styling together using Rack's dark-panel preference. These two authored finishes do not claim arbitrary recoloring through Leviathan's separate Theme module.

Read docs/INTEGRATION.md and docs/ANIMATION.md for the complete interface and signal-tap contract.

## Edit and rebuild

The JSON manifest is the source of truth for **coordinates and labels** in this standalone bundle. The material artwork follows the same functional groups and control anchors; generation references are recorded in `source/IMAGEGEN-PROMPTS.md` and `source/PROVENANCE.json`. A future change to control geometry also requires checking its surrounding raster surface. For label changes, export adjustments, or rebuilding the supplied materials, update the relevant source, then run:

    python scripts/build_assets.py
    python scripts/build_preview.py
    python scripts/make_presentation.py
    python scripts/validate_bundle.py

Build dependencies: Python 3.10+, Pillow, fontTools and the Inkscape CLI. No online service or image-generation account is required to rebuild the supplied artwork into panel assets. The original material images are included.

The editable SVGs are convenience exports with editable text and hidden component anchors; edits made directly to those exports are not read back into the JSON. If the project adopts Leviathan's master-SVG/split-label workflow, make that project's master the sole authority and run its normal splitter and anchor-atlas generator.

To verify the animation model without a Rack window:

    c++ -std=c++11 -O2 -Isrc/vesper scripts/verify_motion.cpp -o /tmp/vesper-verify
    /tmp/vesper-verify

## Verification and remaining integration

Revision 0.2 established the stereo animation/telemetry model checks under optimized and fast-math builds, including independent channel activity, mean-power aggregation, silence, pre-delay, stale telemetry, and reduced motion. It also established C++11 installer/header syntax checks against actual Rack SDK headers. Revision 0.3 retains that implementation and geometry. Its changed materials and label styling require their own export, parser, visual, and preview-load checks; `docs/VALIDATION.md` separates those current surface checks from the carried-forward engineering results. These model checks do not validate a stereo reverb or the private processor's routing.

A full plugin link, a live Rack session and the processor telemetry wiring are still required in the target project. This bundle contains panel assets and UI code, not a completed reverb processor. No repository changes were committed or published.

