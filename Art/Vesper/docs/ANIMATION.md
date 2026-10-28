# VESPER echo field

`VesperEchoField.hpp` adds an original, module-relevant animation to the central oval cavity. It is a **qualitative visualization of the reverb's controls and measured signal energy**, not a calculated acoustic room, measured impulse response, RT60 meter, spectrum, or visualization of the processor's internal delay topology.

The installed widget occupies **132 × 66 Rack pixels**, with its upper-left corner at **(84, 38)** in the proposed panel. The installer applies this layout rectangle; drawing follows `box.size`. The background is an opaque dark ellipse with transparent corners, allowing the raster panel's sculpted oval rim to remain visible.

## What the display means

| Signal or effective control | Visible response |
|---|---|
| Size | The sculpted room boundary expands; the schematic wavefront transit slows as the room becomes larger. |
| Decay | Emitted contours persist longer. This is an artistic mapping, not a seconds-to-RT60 conversion. |
| Reverse | Contours travel inward first; changing Reverse reverses their existing travel continuously. |
| Depth | The paths flex. Its sign changes the deformation character and its magnitude sets the amount. |
| Speed | Drives the deformation phase from the effective modulation frequency. |
| Effective input left / right RMS | Brighten two subtly separated cyan/violet source indicators near the center. These indicate channel activity, not stereo width or phase. |
| Combined input energy and input onsets | Launch shared energy packets. Sustained input generates a sparse sampled contour train. |
| Pre-delay | Each packet waits in a finite queue for the effective pre-delay, expressed in seconds, before becoming visible. |
| Wet left / right RMS | Control the cyan left and violet right halves independently, including the return points near the rim. |
| No input | No new periodic source is invented. Existing packets may fade, delayed packets may arrive, and an actual wet tail can remain visible. |
| No fresh telemetry | After 350 ms without a publication, signal activity fades and queued packets are discarded. |

The input/wet RMS reference is a host decision. Publish consistently normalized **RMS values**, not RMS-squared power, peak voltage, knob positions, or arbitrary animation amplitude. A square-root display curve improves visibility of quiet real signals. A normalized input floor of 0.0015 suppresses insignificant visual activity; it does not gate audio.

### Stereo input semantics

Publish `inputLeftRms01` and `inputRightRms01` from the **effective** input channels after the host's already-implemented jack routing/normalization and shared Level stage. The widget observes those two channels; it does not duplicate a mono input, sum stereo audio, choose a right-only policy, or implement the reverb's stereo processing.

If the host routes a single mono source to both channels, the two source indicators show the same measured activity. If it preserves two independent inputs, the indicators follow those inputs independently. Equal indicator brightness does not imply mono: RMS contains no phase or correlation information.

Packet activity uses the square root of mean channel power:

```cpp
combinedInputRms01 = std::sqrt(0.5f *
    (inputLeftRms01 * inputLeftRms01
   + inputRightRms01 * inputRightRms01));
```

This is computed from separately measured, nonnegative channel RMS values. It is **not** RMS of the signed `(left + right) / 2` audio sum. Equal-level, opposite-polarity channels therefore remain visibly active; their already-measured powers cannot cancel. Two equal input magnitudes preserve their common level, while a single effective channel contributes half of the combined mean power. None of this changes the audio signal.

The inner source pair represents input activity. The contour halves and outer return points still represent **wet output** left/right. Their channel balance can legitimately differ from the input balance because of the processor's stereo behavior. A shared onset counter may respond to an onset on either effective input; a detector based only on signed channel summing would lose some real stereo onsets.

**Bridge migration:** the earlier single `inputRms01` field is replaced by `inputLeftRms01` and `inputRightRms01`. Publish both effective-channel measurements; do not populate them from a guessed mono sum. No other telemetry field changes.

Wavefronts reflect schematically between the source and the oval boundary. Their travel time and persistence are deliberately chosen for readability. They are not actual delays in the audio path. The visible phase rate is limited to 6 Hz so a 30 Hz display does not pretend to resolve arbitrarily fast modulation. The queue accepts at most 60 seconds of visual pre-delay as a defensive bound; that is **not** a proposed DSP control range.

## Widget API

```cpp
#include "VesperEchoField.hpp"

auto* field = new vesper_ui::VesperEchoField;
field->box.pos = rack::math::Vec(84.f, 38.f);
field->box.size = rack::math::Vec(132.f, 66.f);
field->telemetry = module ? &module->echoTelemetry : nullptr;
field->setLightTheme(false);   // Border styling only; the display well stays dark.
field->setEnabled(true);
field->setReducedMotion(false);
addChild(field);
```

All setters and pointer binding belong to the UI thread. `telemetry` is a non-owning pointer whose lifetime must cover the widget's use. The standard Rack `ModuleWidget`/module lifecycle can provide this ownership. Do not bind a temporary snapshot or replace a module-owned object while the UI reads it.

`setEnabled(false)` removes the emissive content and stops updates while preserving the dark well. `setReducedMotion(true)` removes traveling contours and phase motion; three static contours show gently smoothed real stereo energy. Neither option changes DSP. Persist these preferences in the host's existing UI-settings mechanism if desired.

### Browser and demonstration behavior

A null telemetry pointer produces a quiet, static room outline. **There is no default synthetic animation in the module browser.** An editor or explicitly labeled demonstration may opt in with `field->setDemoPreview(true)`. This affects only a null-telemetry widget; real module telemetry always takes precedence. Any preview that enables it should visibly identify itself as a demonstration.

## Audio-to-UI contract

The processor owns one `vesper_ui::EchoTelemetry`. Its `publish(const EchoSnapshot&)` method uses always-lock-free 32-bit unsigned atomic stores. Float values are bit-encoded without type punning. Compile-time assertions reject platforms without 32-bit IEEE floats or always-lock-free integer atomics.

One audio writer publishes about 60–120 times per second. The UI reads relaxed independent values. An occasional mixture of adjacent publications is acceptable because the data is cosmetic; this is intentionally not a coherent transactional snapshot. No UI reader writes to the engine. There are no mutexes, memory allocation, CAS retries, audio-thread geometry generation, GL calls, filesystem calls, or wall-clock queries in `publish()`.

The publisher supplies:

```cpp
vesper_ui::EchoSnapshot state;
state.size01 = effectiveSizeForDisplay;       // normalized 0..1 after CV/modes
state.decay01 = effectiveDecayForDisplay;     // normalized 0..1 after CV/modes
state.depthSigned = effectiveDepthForDisplay;// normalized -1..+1, center zero
state.speedHz = effectiveModulationHz;       // actual current frequency
state.predelaySeconds = effectivePredelay;   // actual current seconds
state.reverse = effectiveReverse;           // gate + latch + applicable modes
state.inputLeftRms01 = measuredEffectiveInputLeftRms / displayReferenceRms;
state.inputRightRms01 = measuredEffectiveInputRightRms / displayReferenceRms;
state.wetLeftRms01 = measuredWetLeftRms / displayReferenceRms;
state.wetRightRms01 = measuredWetRightRms / displayReferenceRms;
state.onsetSerial = inputOnsetCounter;       // onsets on either effective input
state.onsetStrength01 = mostRecentOnsetStrength;
echoTelemetry.publish(state);
```

The existing processor supplies the named effective controls. No parameter IDs, nonlinear tapers, legal ranges, or DSP equations are invented by this header. In particular, do not simply send the manual knob position when a CV or external clock has changed the effective state.

### Obtaining the RMS taps

Accumulate squared samples in four audio-thread-owned `double` sums and a sample count over roughly 10–16 ms. Use the two effective signals entering the reverb after the existing routing and input-level stage for the input taps, and the left/right wet signals before dry/wet mixing for the output taps. Divide each sum by the actual count and take its square root at publication time. Normalize all four by the same positive, finite reference RMS chosen for the processor. Reset sums and count after publication. No normalization or stereo DSP is implemented by this metering sketch.

For example, this processor-side sketch sits alongside the existing DSP:

```cpp
// Members, owned exclusively by the audio thread:
double visualInLeftSquare = 0.0, visualInRightSquare = 0.0;
double visualWetLeftSquare = 0.0, visualWetRightSquare = 0.0;
unsigned visualSamples = 0;
unsigned visualOnsetCount = 0;
float visualLastOnsetStrength = 0.f;
vesper_ui::EchoTelemetry echoTelemetry;

// Once per processed audio sample, after finite audio taps are available:
visualInLeftSquare += double(effectiveInputLeft) * effectiveInputLeft;
visualInRightSquare += double(effectiveInputRight) * effectiveInputRight;
visualWetLeftSquare += double(wetLeft) * wetLeft;
visualWetRightSquare += double(wetRight) * wetRight;
++visualSamples;

// Existing per-channel or energy-domain onset detection supplies this event:
if (actualLeftOrRightInputOnset) {
    ++visualOnsetCount;
    visualLastOnsetStrength = normalizedOnsetStrength;
}

// Approximately 100 Hz; update this interval on sample-rate changes.
if (visualSamples >= visualPublishSamples) {
    const double inverseCount = 1.0 / double(visualSamples);
    // Fill effective control fields as above, then:
    state.inputLeftRms01 = float(std::sqrt(visualInLeftSquare * inverseCount))
                        / displayReferenceRms;
    state.inputRightRms01 = float(std::sqrt(visualInRightSquare * inverseCount))
                         / displayReferenceRms;
    state.wetLeftRms01 = float(std::sqrt(visualWetLeftSquare * inverseCount))
                      / displayReferenceRms;
    state.wetRightRms01 = float(std::sqrt(visualWetRightSquare * inverseCount))
                       / displayReferenceRms;
    state.onsetSerial = visualOnsetCount;
    state.onsetStrength01 = visualLastOnsetStrength;
    echoTelemetry.publish(state);
    visualInLeftSquare = visualInRightSquare = 0.0;
    visualWetLeftSquare = visualWetRightSquare = 0.0;
    visualSamples = 0;
}
```

This is an integration sketch; the named audio taps, input onset detector, effective controls, positive display reference, sample-rate-aware publication interval, and declaration of `state` must come from the host module. If no onset detector exists yet, leave `onsetSerial` at zero: the UI's measured input-rise detection and level-dependent contour sampling still function. The optional onset counter improves capture of short impulses between UI frames.

### Work limits and rendering

The UI advances at a nominal maximum of 30 updates per second with no accumulated catch-up loop. It owns 12 active packets, 16 delayed packets and 64 contour points. A new item overwrites the oldest slot when a pool is full. Multiple unseen onset increments are coalesced into one visual packet rather than replayed as a burst. Long pauses clear old motion. All floating telemetry is finite-checked and clamped before geometry.

Ordinary `draw()` supplies the static oval background. `drawLayer(..., 1)` supplies the emissive room and contours, using Rack's light layer. The implementation uses NanoVG paths only: it owns no shader, GL resource, texture, or framebuffer. Rack's renderer may itself use the GPU, so this should be described as **no custom GPU pipeline**, not as rendering without a GPU.

Do not put the animated widget inside an indefinitely cached framebuffer. The surrounding static raster panel may retain its normal cache. The widget is noninteractive and does not intercept controls or cables.

## Verification and limits

The bundle's animation is a UI implementation, not a reverb implementation. Connecting it to a real module and checking the actual effective-control mappings and RMS tap placement remain host integration work. Validate silence, bypass/stopped processing, reverse changes, extreme modulation, pre-delay changes, rapid preset changes, the reduced-motion setting, and deletion/reopening of the module in Rack. Also check each input independently, the host's mono normalization, unequal input/output balances, and opposite-polarity stereo sources against the actual processor.

The standalone model checks verify independent channel telemetry, power-domain aggregation, and preserved motion/silence limits. They do not run a stereo reverb or validate a real audio routing implementation. Because RMS values have no sign, they cannot themselves be an audio-phase test.

API references: [Rack Widget](https://vcvrack.com/docs-v2/structrack_1_1widget_1_1Widget), [Rack TransparentWidget](https://vcvrack.com/docs-v2/structrack_1_1widget_1_1TransparentWidget). API signatures were checked against the official Rack 2 SDK headers available during bundle construction.
