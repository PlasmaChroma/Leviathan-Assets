#define VESPER_ECHO_MODEL_ONLY
#include "VesperEchoField.hpp"
#include <cassert>
#include <iostream>

int main() {
    using vesper_ui::EchoSnapshot;
    using vesper_ui::echo_detail::EchoMotion;
    constexpr float dt = 1.f / 30.f;

    EchoSnapshot silence;
    EchoMotion a;
    for (int i = 0; i < 600; ++i) a.advance(silence, dt, true, false);
    assert(a.activeRingCount() == 0);
    assert(a.inputLeft == 0.f && a.inputRight == 0.f && a.input == 0.f);
    assert(a.left == 0.f && a.right == 0.f);

    // Independent source indicators retain channel identity. Wet return
    // balance is deliberately different and must not replace input balance.
    EchoSnapshot stereo;
    stereo.inputLeftRms01 = 0.8f;
    stereo.inputRightRms01 = 0.2f;
    stereo.wetLeftRms01 = 0.1f;
    stereo.wetRightRms01 = 0.7f;
    EchoMotion stereoMotion;
    for (int i = 0; i < 60; ++i) stereoMotion.advance(stereo, dt, true, true);
    assert(std::fabs(stereoMotion.inputLeft - 0.8f) < 0.0001f);
    assert(std::fabs(stereoMotion.inputRight - 0.2f) < 0.0001f);
    assert(stereoMotion.inputLeft > stereoMotion.inputRight);
    assert(stereoMotion.left < stereoMotion.right);
    const float combined = std::sqrt(0.5f * (0.8f * 0.8f + 0.2f * 0.2f));
    assert(std::fabs(stereoMotion.input - combined) < 0.0001f);

    EchoSnapshot leftOnly, rightOnly;
    leftOnly.inputLeftRms01 = 0.8f;
    rightOnly.inputRightRms01 = 0.8f;
    EchoMotion leftSource, rightSource;
    for (int i = 0; i < 60; ++i) {
        leftSource.advance(leftOnly, dt, true, false);
        rightSource.advance(rightOnly, dt, true, false);
    }
    assert(leftSource.inputLeft > 0.79f && leftSource.inputRight == 0.f);
    assert(rightSource.inputRight > 0.79f && rightSource.inputLeft == 0.f);
    assert(std::fabs(leftSource.input - rightSource.input) < 0.0001f);
    assert(std::fabs(leftSource.input - std::sqrt(0.5f * 0.8f * 0.8f)) < 0.0001f);
    assert(leftSource.activeRingCount() > 0 && rightSource.activeRingCount() > 0);

    // RMS is nonnegative and contains no phase. Equal channel magnitudes
    // could describe same-polarity OR opposite-polarity waveforms; here we
    // test only that their already-measured powers do not cancel or double.
    // This is not a test of the host's stereo DSP or mono normalization.
    EchoSnapshot equalMagnitudes;
    equalMagnitudes.inputLeftRms01 = equalMagnitudes.inputRightRms01 = 0.8f;
    EchoMotion equalSources;
    for (int i = 0; i < 60; ++i) equalSources.advance(equalMagnitudes, dt, true, false);
    assert(std::fabs(equalSources.input - 0.8f) < 0.0001f);
    assert(equalSources.activeRingCount() > 0);

    EchoSnapshot impulse;
    impulse.onsetSerial = 1;
    impulse.onsetStrength01 = 0.7f;
    impulse.predelaySeconds = 0.25f;
    EchoMotion delayed;
    for (int i = 0; i < 6; ++i) delayed.advance(impulse, dt, true, false);
    assert(delayed.activeRingCount() == 0);
    for (int i = 0; i < 3; ++i) delayed.advance(impulse, dt, true, false);
    assert(delayed.activeRingCount() == 1);

    EchoMotion backward;
    impulse.predelaySeconds = 0.f;
    impulse.reverse = true;
    backward.advance(impulse, dt, true, false);
    const float firstPosition = backward.rings[0].position;
    assert(firstPosition < 1.f && firstPosition > 0.f);
    backward.advance(impulse, dt, true, false);
    assert(backward.rings[0].position < firstPosition);
    impulse.reverse = false;
    const float priorPosition = backward.rings[0].position;
    backward.advance(impulse, dt, true, false);
    assert(backward.rings[0].position > priorPosition);

    EchoMotion still;
    EchoSnapshot energy;
    energy.inputLeftRms01 = 0.6f;
    energy.inputRightRms01 = 0.4f;
    energy.wetLeftRms01 = 0.7f;
    energy.wetRightRms01 = 0.2f;
    energy.speedHz = 1.f;
    for (int i = 0; i < 60; ++i) still.advance(energy, dt, true, true);
    assert(still.activeRingCount() == 0);
    assert(still.phase == 0.f);
    assert(still.inputLeft > still.inputRight && still.inputRight > 0.f);
    assert(still.left > still.right && still.right > 0.f);
    for (int i = 0; i < 120; ++i) still.advance(energy, dt, false, false);
    assert(still.activeRingCount() == 0);
    assert(still.inputLeft == 0.f && still.inputRight == 0.f && still.input == 0.f);
    assert(still.left == 0.f && still.right == 0.f);

    EchoMotion bounded;
    energy.predelaySeconds = 60.f;
    for (int i = 0; i < 6000; ++i) {
        ++energy.onsetSerial;
        energy.onsetStrength01 = 0.7f;
        bounded.advance(energy, dt, true, false);
        assert(bounded.activeRingCount() <= EchoMotion::maxRings);
    }
    std::size_t pending = 0;
    for (const auto& item : bounded.pending) if (item.active) ++pending;
    assert(pending == EchoMotion::maxPending);

    vesper_ui::EchoTelemetry telemetry;
    EchoSnapshot invalid;
    invalid.size01 = std::numeric_limits<float>::quiet_NaN();
    invalid.decay01 = std::numeric_limits<float>::infinity();
    invalid.inputLeftRms01 = -std::numeric_limits<float>::infinity();
    invalid.inputRightRms01 = std::numeric_limits<float>::quiet_NaN();
    invalid.predelaySeconds = 1.e30f;
    invalid.speedHz = -10.f;
    invalid.depthSigned = 50.f;
    invalid.onsetSerial = 42;
    telemetry.publish(invalid);
    const auto clean = telemetry.read();
    assert(clean.size01 == 0.f && clean.decay01 == 0.f);
    assert(clean.inputLeftRms01 == 0.f && clean.inputRightRms01 == 0.f);
    assert(clean.predelaySeconds == 60.f && clean.speedHz == 0.f && clean.depthSigned == 1.f);
    assert(clean.onsetSerial == 42 && clean.heartbeat == 1);
    telemetry.publish(silence);
    assert(telemetry.read().heartbeat == 2);
    telemetry.publish(stereo);
    const auto channels = telemetry.read();
    assert(channels.inputLeftRms01 == 0.8f && channels.inputRightRms01 == 0.2f);
    assert(channels.wetLeftRms01 == 0.1f && channels.wetRightRms01 == 0.7f);
    assert(channels.heartbeat == 3);

    std::cout << "PASS: stereo channel identity, power-domain aggregation, silence, "
                 "predelay queue, reverse continuity, reduced motion, "
                 "stale telemetry, bounded pools, finite sanitation, heartbeat\n";
}
