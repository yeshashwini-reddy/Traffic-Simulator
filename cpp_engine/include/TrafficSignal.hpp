#pragma once

#include "TrafficTypes.hpp"
#include "json_lite.hpp"

namespace traffic {

class TrafficSignal {
public:
    TrafficSignal() = default;

    void configure(double ns_green, double ew_green, double yellow, double all_red);
    void set_pending_timings(double ns_green, double ew_green);
    void set_manual_mode(bool manual, SignalPhase requested_green_phase = SignalPhase::NS_GREEN);
    void request_emergency_priority(Direction emergency_dir);
    void update(double dt);
    void reset();

    SignalPhase phase() const { return phase_; }
    SignalColor color_for(Direction dir) const;
    double phase_elapsed() const { return phase_elapsed_; }
    double phase_duration() const { return current_phase_duration(); }
    double remaining_in_phase() const;
    double cycle_duration() const { return ns_green_ + ew_green_ + 2.0 * (yellow_ + all_red_); }
    double ns_green() const { return ns_green_; }
    double ew_green() const { return ew_green_; }
    double yellow_duration() const { return yellow_; }
    double all_red_duration() const { return all_red_; }
    bool is_manual() const { return manual_mode_; }
    bool emergency_active() const { return emergency_active_; }

    json::Value to_json() const;

private:
    SignalPhase phase_ = SignalPhase::NS_GREEN;
    double phase_elapsed_ = 0.0;

    double ns_green_ = 24.0;
    double ew_green_ = 24.0;
    double yellow_ = 3.0;
    double all_red_ = 2.0;

    bool has_pending_timings_ = false;
    double pending_ns_green_ = 24.0;
    double pending_ew_green_ = 24.0;

    bool manual_mode_ = false;
    SignalPhase manual_target_ = SignalPhase::NS_GREEN;

    bool emergency_active_ = false;
    Direction emergency_dir_ = Direction::North;
    double emergency_hold_timer_ = 0.0;

    double current_phase_duration() const;
    void advance_phase();
    void apply_pending_if_any();
};

} // namespace traffic
