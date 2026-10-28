#pragma once

// VESPER / Leviathan Pro -- qualitative echo-field display, Rack 2.
// Original UI implementation. No reverb algorithm or acoustic model is included.
// C++11 compatible. Audio publishes numbers; all geometry is UI-thread work.

#ifndef VESPER_ECHO_MODEL_ONLY
#include <rack.hpp>
#endif
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>

namespace vesper_ui {

namespace echo_detail {

// Avoid an atomic<float> implementation that silently uses a library lock.
// Four-byte unsigned integer loads/stores are always lock-free on the targets
// accepted by this header. No compare/exchange or retry loop is used.
static_assert(sizeof(unsigned int) == 4, "VESPER needs a 32-bit unsigned int");
static_assert(ATOMIC_INT_LOCK_FREE == 2, "VESPER telemetry needs lock-free integers");
static_assert(sizeof(float) == 4 && std::numeric_limits<float>::is_iec559,
              "VESPER telemetry needs IEEE-754 binary32 floats");

inline unsigned int bits(float value) noexcept {
    unsigned int result;
    std::memcpy(&result, &value, sizeof(result));
    return result;
}

inline float fromBits(unsigned int value) noexcept {
    float result;
    std::memcpy(&result, &value, sizeof(result));
    return result;
}

// Bit classification remains meaningful in hosts built with -ffast-math.
inline bool finite(float value) noexcept {
    return (bits(value) & 0x7f800000u) != 0x7f800000u;
}

inline float limit(float value, float minimum, float maximum,
                   float fallback = 0.f) noexcept {
    return finite(value) ? std::max(minimum, std::min(maximum, value)) : fallback;
}

inline float unit(float value) noexcept { return limit(value, 0.f, 1.f); }

// Combine channel powers, never signed audio samples. The inputs are separate
// nonnegative RMS measurements after the host's routing and shared input gain.
// Equal magnitudes retain their level regardless of the unseen audio phase.
inline float stereoRms(float left, float right) noexcept {
    left = unit(left);
    right = unit(right);
    return std::sqrt(0.5f * (left * left + right * right));
}

inline float approach(float current, float target, float dt,
                      float rise, float fall) noexcept {
    const float tau = target > current ? rise : fall;
    return target + (current - target) * std::exp(-dt / tau);
}

struct AtomicFloat {
    std::atomic<unsigned int> word;
    explicit AtomicFloat(float value = 0.f) noexcept : word(bits(value)) {}
    void store(float value) noexcept {
        word.store(bits(value), std::memory_order_relaxed);
    }
    float load() const noexcept {
        return fromBits(word.load(std::memory_order_relaxed));
    }
};

} // namespace echo_detail

// All normalized controls describe the processor's EFFECTIVE values after CV,
// mode/clock handling and clamping. These are display values, never DSP inputs.
struct EchoSnapshot {
    float size01 = 0.5f;
    float decay01 = 0.5f;
    float depthSigned = 0.f;          // -1..+1; sign selects path character.
    float speedHz = 0.f;              // Effective modulation frequency in Hz.
    float predelaySeconds = 0.f;      // Effective pre-delay in seconds.
    float inputLeftRms01 = 0.f;       // Effective input RMS / reference RMS.
    float inputRightRms01 = 0.f;      // After host routing + shared Level stage.
    float wetLeftRms01 = 0.f;         // Wet taps, before dry/wet summing.
    float wetRightRms01 = 0.f;
    float onsetStrength01 = 0.f;      // Latch strength of most recent onset.
    unsigned int onsetSerial = 0;    // Increment on actual input onsets.
    unsigned int heartbeat = 0;      // Assigned by publish(); ignored on input.
    bool reverse = false;            // Effective reverse, including gate/latch.
};

// One audio writer, one UI reader. Independent relaxed values deliberately do
// not form a coherent transaction: an occasional mixed cosmetic frame is safe.
// The UI never writes these fields or sends their values back to the engine.
struct EchoTelemetry {
    echo_detail::AtomicFloat size01{0.5f}, decay01{0.5f}, depthSigned{0.f};
    echo_detail::AtomicFloat speedHz{0.f}, predelaySeconds{0.f};
    echo_detail::AtomicFloat inputLeftRms01{0.f}, inputRightRms01{0.f};
    echo_detail::AtomicFloat wetLeftRms01{0.f}, wetRightRms01{0.f};
    echo_detail::AtomicFloat onsetStrength01{0.f};
    std::atomic<unsigned int> onsetSerial{0}, heartbeat{0}, reverse{0};

    // Call at approximately 60--120 Hz from the audio thread, not for every
    // sample. All operations are bounded stores; no allocation, mutex, GL,
    // wall-clock query, filesystem access, or UI access occurs here.
    void publish(const EchoSnapshot& s) noexcept {
        using namespace echo_detail;
        size01.store(unit(s.size01));
        decay01.store(unit(s.decay01));
        depthSigned.store(limit(s.depthSigned, -1.f, 1.f));
        // These are defensive DISPLAY limits, not processor parameter ranges.
        speedHz.store(limit(s.speedHz, 0.f, 100000.f));
        predelaySeconds.store(limit(s.predelaySeconds, 0.f, 60.f));
        inputLeftRms01.store(unit(s.inputLeftRms01));
        inputRightRms01.store(unit(s.inputRightRms01));
        wetLeftRms01.store(unit(s.wetLeftRms01));
        wetRightRms01.store(unit(s.wetRightRms01));
        onsetStrength01.store(unit(s.onsetStrength01));
        reverse.store(s.reverse ? 1u : 0u, std::memory_order_relaxed);
        onsetSerial.store(s.onsetSerial, std::memory_order_relaxed);
        heartbeat.store(++writerHeartbeat_, std::memory_order_relaxed);
    }

    EchoSnapshot read() const noexcept {
        using namespace echo_detail;
        EchoSnapshot s;
        s.size01 = unit(size01.load());
        s.decay01 = unit(decay01.load());
        s.depthSigned = limit(depthSigned.load(), -1.f, 1.f);
        s.speedHz = limit(speedHz.load(), 0.f, 100000.f);
        s.predelaySeconds = limit(predelaySeconds.load(), 0.f, 60.f);
        s.inputLeftRms01 = unit(inputLeftRms01.load());
        s.inputRightRms01 = unit(inputRightRms01.load());
        s.wetLeftRms01 = unit(wetLeftRms01.load());
        s.wetRightRms01 = unit(wetRightRms01.load());
        s.onsetStrength01 = unit(onsetStrength01.load());
        s.reverse = reverse.load(std::memory_order_relaxed) != 0;
        s.onsetSerial = onsetSerial.load(std::memory_order_relaxed);
        s.heartbeat = heartbeat.load(std::memory_order_relaxed);
        return s;
    }

private:
    unsigned int writerHeartbeat_ = 0; // Accessed only by the audio writer.
};

namespace echo_detail {

// Fixed-capacity state can also be exercised without creating a Rack window.
struct EchoMotion {
    enum { maxRings = 12, maxPending = 16, contourPoints = 64 };
    struct Ring {
        float position = 0.f; // Triangle-wave travel coordinate in [0, 2).
        float strength = 0.f;
        float age = 0.f;
        bool active = false;
    };
    struct Pending {
        float remaining = 0.f;
        float strength = 0.f;
        bool active = false;
    };
    std::array<Ring, maxRings> rings;
    std::array<Pending, maxPending> pending;
    EchoSnapshot view;
    float inputLeft = 0.f, inputRight = 0.f, input = 0.f;
    float left = 0.f, right = 0.f, phase = 0.f; // left/right are wet returns.
    float sourceClock = 0.f;
    unsigned int lastOnset = 0;
    unsigned int nextRing = 0, nextPending = 0;
    bool inputWasActive = false;

    void clearMotion() noexcept {
        for (auto& ring : rings) ring = Ring();
        for (auto& item : pending) item = Pending();
        sourceClock = 0.f;
        inputWasActive = false;
    }

    void queue(float strength, float seconds) noexcept {
        Pending& item = pending[nextPending++ % maxPending];
        item.remaining = limit(seconds, 0.f, 60.f);
        item.strength = unit(strength);
        item.active = item.strength > 0.001f;
    }

    void emit(float strength) noexcept {
        Ring& ring = rings[nextRing++ % maxRings];
        ring.position = view.reverse ? 1.f : 0.f;
        ring.strength = unit(strength);
        ring.age = 0.f;
        ring.active = true;
    }

    void advance(const EchoSnapshot& s, float dt, bool fresh,
                 bool reducedMotion) noexcept {
        dt = limit(dt, 0.f, 0.1f);
        view.size01 = approach(view.size01, unit(s.size01), dt, 0.12f, 0.12f);
        view.decay01 = approach(view.decay01, unit(s.decay01), dt, 0.12f, 0.12f);
        view.depthSigned = approach(view.depthSigned,
                                   limit(s.depthSigned, -1.f, 1.f), dt, 0.12f, 0.12f);
        view.speedHz = limit(s.speedHz, 0.f, 100000.f);
        view.predelaySeconds = limit(s.predelaySeconds, 0.f, 60.f);
        view.reverse = s.reverse;
        const float inL = fresh ? unit(s.inputLeftRms01) : 0.f;
        const float inR = fresh ? unit(s.inputRightRms01) : 0.f;
        const float in = stereoRms(inL, inR);
        const float outL = fresh ? unit(s.wetLeftRms01) : 0.f;
        const float outR = fresh ? unit(s.wetRightRms01) : 0.f;
        inputLeft = approach(inputLeft, inL, dt, 0.025f, 0.16f);
        inputRight = approach(inputRight, inR, dt, 0.025f, 0.16f);
        left = approach(left, outL, dt, 0.045f, 0.24f);
        right = approach(right, outR, dt, 0.045f, 0.24f);
        if (inputLeft < 0.00001f) inputLeft = 0.f;
        if (inputRight < 0.00001f) inputRight = 0.f;
        input = stereoRms(inputLeft, inputRight);
        if (left < 0.00001f) left = 0.f;
        if (right < 0.00001f) right = 0.f;

        const bool newOnset = s.onsetSerial != lastOnset;
        lastOnset = s.onsetSerial;
        if (reducedMotion) {
            clearMotion();
            return; // Static geometry and gently changing energy only.
        }
        // Rate is deliberately capped for a readable 30 Hz UI, not aliased
        // as a supposed measurement of an audio-rate modulator.
        phase += dt * std::min(view.speedHz, 6.f);
        phase -= std::floor(phase);

        if (!fresh) {
            for (auto& item : pending) item.active = false;
            inputWasActive = false;
        } else {
            const bool activeInput = in > 0.0015f;
            const bool measuredRise = activeInput && !inputWasActive;
            sourceClock += dt;
            // A sustained real input is sampled into a sparse contour train.
            // There is no periodic source when the input falls below the
            // visual floor. This is energy sampling, not invented transients.
            const float cadence = 0.25f + 0.25f * view.size01;
            if (newOnset || measuredRise || (activeInput && sourceClock >= cadence)) {
                const float strength = newOnset
                    ? std::max(unit(s.onsetStrength01), in) : in;
                if (strength > 0.001f) queue(strength, view.predelaySeconds);
                sourceClock = 0.f;
            }
            inputWasActive = activeInput;
        }

        for (auto& item : pending) {
            if (!item.active) continue;
            item.remaining -= dt;
            if (item.remaining <= 0.f) {
                emit(item.strength);
                item.active = false;
            }
        }
        const float travel = 0.32f + 0.78f * view.size01;
        const float tau = 0.22f + 2.6f * view.decay01;
        const float attenuation = std::exp(-dt / (fresh ? tau : 0.12f));
        for (auto& ring : rings) {
            if (!ring.active) continue;
            ring.age += dt;
            ring.strength *= attenuation;
            ring.position += (view.reverse ? -1.f : 1.f) * dt / travel;
            ring.position -= 2.f * std::floor(ring.position * 0.5f);
            if (ring.strength < 0.001f || ring.age > 12.f) ring.active = false;
        }
    }

    std::size_t activeRingCount() const noexcept {
        std::size_t n = 0;
        for (const auto& ring : rings) if (ring.active) ++n;
        return n;
    }
};

} // namespace echo_detail

#ifndef VESPER_ECHO_MODEL_ONLY
struct VesperEchoField : rack::widget::TransparentWidget {
    // Module owns this object; widget never owns/deletes the pointer. Bind only
    // from the UI thread. Set nullptr for the ordinary static browser preview.
    const EchoTelemetry* telemetry = nullptr;

    VesperEchoField() {
        box.size = rack::math::Vec(126.f, 70.f);
        for (int i = 0; i <= echo_detail::EchoMotion::contourPoints; ++i) {
            const float a = tau_ * static_cast<float>(i)
                          / echo_detail::EchoMotion::contourPoints;
            units_[i] = rack::math::Vec(std::cos(a), std::sin(a));
            harmonics_[i] = rack::math::Vec(std::cos(2.f * a), std::sin(3.f * a));
        }
    }

    void setEnabled(bool value) noexcept {
        if (enabled_ == value) return;
        enabled_ = value;
        motion_.clearMotion();
        motion_.inputLeft = motion_.inputRight = motion_.input = 0.f;
        motion_.left = motion_.right = 0.f;
        nextTick_ = 0.;
    }
    bool isEnabled() const noexcept { return enabled_; }
    void setReducedMotion(bool value) noexcept {
        if (reducedMotion_ == value) return;
        reducedMotion_ = value;
        motion_.clearMotion();
    }
    bool isReducedMotion() const noexcept { return reducedMotion_; }
    void setDemoPreview(bool value) noexcept {
        demoPreview_ = value;
        demoEpoch_ = rack::system::getTime();
        motion_.clearMotion();
        motion_.lastOnset = 0;
        nextTick_ = 0.;
    }
    bool isDemoPreview() const noexcept { return demoPreview_; }
    void setLightTheme(bool value) noexcept { lightTheme_ = value; }
    std::size_t activeRingCount() const noexcept { return motion_.activeRingCount(); }

    void step() override {
        rack::widget::TransparentWidget::step();
        if (!enabled_ || !isVisible()) return;
        const double now = rack::system::getTime();
        if (now < nextTick_) return;
        float dt = lastTick_ > 0. ? static_cast<float>(now - lastTick_) : 1.f / 30.f;
        lastTick_ = now;
        nextTick_ = std::max(nextTick_ + 1. / 30., now + 1. / 120.);
        // Never replay an accumulated burst after a hidden/minimized window.
        if (dt > 0.25f) {
            motion_.clearMotion();
            dt = 1.f / 30.f;
        }
        dt = echo_detail::limit(dt, 0.f, 0.1f);
        EchoSnapshot s;
        bool fresh = false;
        if (telemetry) {
            s = telemetry->read();
            if (telemetry != lastTelemetry_) {
                lastTelemetry_ = telemetry;
                motion_.clearMotion();
                motion_.lastOnset = s.onsetSerial;
                lastHeartbeat_ = s.heartbeat;
                lastPublication_ = now;
            } else if (s.heartbeat != lastHeartbeat_) {
                lastHeartbeat_ = s.heartbeat;
                lastPublication_ = now;
            }
            fresh = (now - lastPublication_) <= 0.35;
        } else if (demoPreview_) {
            lastTelemetry_ = nullptr;
            s = demoSnapshot(static_cast<float>(now - demoEpoch_));
            fresh = true;
        } else {
            lastTelemetry_ = nullptr;
        }
        motion_.advance(s, dt, fresh, reducedMotion_);
    }

    // An opaque oval well only: the four corners remain transparent, allowing
    // the generated sculpted panel rim underneath to show through.
    void draw(const DrawArgs& args) override {
        NVGcontext* vg = args.vg;
        const float w = box.size.x, h = box.size.y;
        if (!(w > 0.f && h > 0.f)) return;
        nvgSave(vg);
        nvgIntersectScissor(vg, 0.f, 0.f, w, h);
        nvgBeginPath(vg);
        nvgEllipse(vg, w * 0.5f, h * 0.5f, w * 0.489f, h * 0.478f);
        nvgFillPaint(vg, nvgLinearGradient(vg, 0.f, 0.f, 0.f, h,
            nvgRGB(2, 7, 13), nvgRGB(5, 10, 19)));
        nvgFill(vg);
        nvgStrokeColor(vg, lightTheme_ ? nvgRGBA(72, 120, 135, 140)
                                     : nvgRGBA(60, 95, 113, 115));
        nvgStrokeWidth(vg, 0.6f);
        nvgStroke(vg);
        // Fixed architectural guide contours; never animated or emissive.
        for (int i = 1; i <= 3; ++i) {
            nvgBeginPath(vg);
            nvgEllipse(vg, w * 0.5f, h * 0.5f,
                       w * (0.12f + 0.095f * i), h * (0.105f + 0.083f * i));
            nvgStrokeColor(vg, nvgRGBA(50, 82, 103, 25));
            nvgStrokeWidth(vg, 0.45f);
            nvgStroke(vg);
        }
        nvgRestore(vg);
        rack::widget::TransparentWidget::draw(args);
    }

    // Rack layer 1 is the emissive/light pass. No GL object, texture,
    // framebuffer, shader, worker, or resource lifetime is owned here.
    void drawLayer(const DrawArgs& args, int layer) override {
        if (layer == 1 && enabled_ && box.size.x > 0.f && box.size.y > 0.f) {
            NVGcontext* vg = args.vg;
            nvgSave(vg);
            nvgIntersectScissor(vg, 0.f, 0.f, box.size.x, box.size.y);
            const float leftEnergy = std::sqrt(motion_.left);
            const float rightEnergy = std::sqrt(motion_.right);
            const float wet = std::max(leftEnergy, rightEnergy);
            const float inputLeftEnergy = std::sqrt(motion_.inputLeft);
            const float inputRightEnergy = std::sqrt(motion_.inputRight);
            const float scale = std::min(box.size.x / 126.f, box.size.y / 70.f);
            // Room size is legible even when quiet, with no activity implied.
            contour(vg, 1.f, 0.f, 0.11f, 0.11f, false, 0.65f * scale);

            if (reducedMotion_) {
                for (int i = 1; i <= 3; ++i) {
                    const float radius = 0.22f + 0.21f * i;
                    contour(vg, radius, motion_.view.depthSigned * 0.06f,
                            leftEnergy * 0.42f, rightEnergy * 0.42f,
                            true, 0.8f * scale);
                }
            } else {
                for (const auto& ring : motion_.rings) {
                    if (!ring.active) continue;
                    const float radius = ring.position <= 1.f
                        ? ring.position : 2.f - ring.position;
                    const float amplitude = std::sqrt(ring.strength);
                    // Input packets retain a faint trace; actual wet L/R
                    // levels supply the dominant brightness and asymmetry.
                    const float l = amplitude * (0.08f + 0.78f * leftEnergy);
                    const float r = amplitude * (0.08f + 0.78f * rightEnergy);
                    contour(vg, radius, motion_.view.depthSigned * 0.11f,
                            l, r, true, (0.65f + 0.3f * amplitude) * scale);
                }
                // A diffuse wet field stays visible for long tails or
                // self-oscillation even after the finite packet pool expires.
                if (wet > 0.003f) {
                    contour(vg, 0.91f, motion_.view.depthSigned * 0.045f,
                            leftEnergy * 0.24f, rightEnergy * 0.24f,
                            true, 0.8f * scale);
                }
            }

            // Two nearby source indicators show effective input L/R energy;
            // their separation does not claim measured stereo width or phase.
            // The outer points and contour halves continue to show wet returns.
            point(vg, box.size.x * 0.47f, box.size.y * 0.5f,
                  (0.85f + 1.25f * inputLeftEnergy) * scale,
                  nvgRGBAf(0.20f, 0.88f, 1.f, inputLeftEnergy * 0.8f));
            point(vg, box.size.x * 0.53f, box.size.y * 0.5f,
                  (0.85f + 1.25f * inputRightEnergy) * scale,
                  nvgRGBAf(0.69f, 0.43f, 1.f, inputRightEnergy * 0.8f));
            point(vg, box.size.x * 0.12f, box.size.y * 0.5f, 1.3f * scale,
                  nvgRGBAf(0.12f, 0.88f, 1.f, leftEnergy * 0.8f));
            point(vg, box.size.x * 0.88f, box.size.y * 0.5f, 1.3f * scale,
                  nvgRGBAf(0.67f, 0.40f, 1.f, rightEnergy * 0.8f));
            nvgRestore(vg);
        }
        rack::widget::TransparentWidget::drawLayer(args, layer);
    }

private:
    static constexpr float tau_ = 6.2831853071795864769f;
    echo_detail::EchoMotion motion_;
    std::array<rack::math::Vec, echo_detail::EchoMotion::contourPoints + 1> units_;
    std::array<rack::math::Vec, echo_detail::EchoMotion::contourPoints + 1> harmonics_;
    const EchoTelemetry* lastTelemetry_ = nullptr;
    unsigned int lastHeartbeat_ = 0;
    double nextTick_ = 0., lastTick_ = 0., lastPublication_ = 0., demoEpoch_ = 0.;
    bool enabled_ = true, reducedMotion_ = false, demoPreview_ = false, lightTheme_ = false;

    static EchoSnapshot demoSnapshot(float elapsed) noexcept {
        EchoSnapshot s;
        const float t = std::max(0.f, elapsed);
        const float cycle = std::floor(t / 1.35f);
        const float age = t - cycle * 1.35f;
        s.size01 = 0.62f; s.decay01 = 0.72f; s.depthSigned = 0.45f;
        s.speedHz = 0.17f; s.predelaySeconds = 0.12f;
        s.inputLeftRms01 = 0.65f * std::exp(-age * 16.f);
        s.inputRightRms01 = 0.51f * std::exp(-age * 13.f);
        s.wetLeftRms01 = age > 0.12f ? 0.6f * std::exp(-(age - 0.12f) * 1.9f) : 0.f;
        s.wetRightRms01 = age > 0.16f ? 0.49f * std::exp(-(age - 0.16f) * 1.55f) : 0.f;
        s.onsetSerial = static_cast<unsigned int>(std::fmod(cycle, 1000000.f)) + 1u;
        s.onsetStrength01 = 0.65f;
        return s;
    }

    rack::math::Vec contourPoint(int index, float radius, float warp,
                                float phaseSin, float phaseCos) const noexcept {
        const rack::math::Vec u = units_[index], hm = harmonics_[index];
        const float movement = phaseSin * hm.x + phaseCos * hm.y;
        const float r = echo_detail::limit(radius + warp * radius * (1.f - radius)
                                          * movement, 0.f, 1.f);
        const float wall = 0.97f + 0.018f * hm.x - 0.012f * hm.y;
        const float rx = box.size.x * (0.315f + 0.115f * motion_.view.size01);
        const float ry = box.size.y * (0.285f + 0.125f * motion_.view.size01);
        return rack::math::Vec(box.size.x * 0.5f + u.x * rx * r * wall,
                               box.size.y * 0.5f + u.y * ry * r * wall);
    }

    void contour(NVGcontext* vg, float radius, float warp,
                 float left, float right, bool glow, float width) const {
        // Each half uses its channel's measured energy. The points split at
        // top/bottom, keeping a clean continuous cyan-left / violet-right field.
        const int count = echo_detail::EchoMotion::contourPoints;
        const float phase = reducedMotion_ ? 0.f : motion_.phase * tau_;
        const float phaseSin = std::sin(phase), phaseCos = std::cos(phase);
        for (int half = 0; half < 2; ++half) {
            const float signalAlpha = echo_detail::unit(half == 0 ? left : right);
            if (signalAlpha <= 0.0005f) continue;
            // Perceptual opacity keeps real quiet trails legible at 100% zoom.
            // Zero remains zero; static architecture retains its muted opacity.
            const float alpha = glow ? 0.95f * std::sqrt(signalAlpha) : signalAlpha;
            const NVGcolor color = half == 0
                ? nvgRGBAf(0.10f, 0.84f, 0.98f, alpha)
                : nvgRGBAf(0.63f, 0.37f, 1.f, alpha);
            nvgBeginPath(vg);
            for (int j = 0; j <= count / 2; ++j) {
                const int i = (count / 4 + half * count / 2 + j) % count;
                const rack::math::Vec p = contourPoint(i, radius, warp, phaseSin, phaseCos);
                if (j == 0) nvgMoveTo(vg, p.x, p.y);
                else nvgLineTo(vg, p.x, p.y);
            }
            if (glow) {
                NVGcolor halo = color;
                halo.a *= 0.12f;
                nvgStrokeColor(vg, halo);
                nvgStrokeWidth(vg, width * 3.8f);
                nvgStroke(vg);
            }
            nvgStrokeColor(vg, color);
            nvgStrokeWidth(vg, width);
            nvgStroke(vg);
        }
    }

    static void point(NVGcontext* vg, float x, float y, float radius, NVGcolor color) {
        if (color.a <= 0.0005f) return;
        nvgBeginPath(vg);
        nvgCircle(vg, x, y, radius * 2.2f);
        NVGcolor halo = color;
        halo.a *= 0.12f;
        nvgFillColor(vg, halo);
        nvgFill(vg);
        nvgBeginPath(vg);
        nvgCircle(vg, x, y, radius);
        nvgFillColor(vg, color);
        nvgFill(vg);
    }
};
#endif // VESPER_ECHO_MODEL_ONLY

} // namespace vesper_ui
