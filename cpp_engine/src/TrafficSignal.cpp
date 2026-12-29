#include "TrafficSignal.hpp"

#include <algorithm>

namespace traffic {

void TrafficSignal::configure(double ns_green, double ew_green, double yellow, double all_red) {
    ns_green_ = std::max(5.0, ns_green);
    ew_green_ = std::max(5.0, ew_green);
    yellow_ = std::max(1.0, yellow);
    all_red_ = std::max(0.5, all_red);
    pending_ns_green_ = ns_green_;
    pending_ew_green_ = ew_green_;
    has_pending_timings_ = false;
}

void TrafficSignal::set_pending_timings(double ns_green, double ew_green) {
    pending_ns_green_ = std::max(5.0, ns_green);
    pending_ew_green_ = std::max(5.0, ew_green);
    has_pending_timings_ = true;
}

void TrafficSignal::set_manual_mode(bool manual, SignalPhase requested_green_phase) {
    manual_mode_ = manual;
    if (manual) {
        manual_target_ = (requested_green_phase == SignalPhase::EW_GREEN)
                             ? SignalPhase::EW_GREEN
                             : SignalPhase::NS_GREEN;
        if (manual_target_ == SignalPhase::NS_GREEN && phase_ == SignalPhase::EW_GREEN) {
            phase_ = SignalPhase::EW_YELLOW;
            phase_elapsed_ = 0.0;
        } else if (manual_target_ == SignalPhase::EW_GREEN && phase_ == SignalPhase::NS_GREEN) {
            phase_ = SignalPhase::NS_YELLOW;
            phase_elapsed_ = 0.0;
        }
    }
}

void TrafficSignal::request_emergency_priority(Direction emergency_dir) {
    emergency_active_ = true;
    emergency_dir_ = emergency_dir;
    emergency_hold_timer_ = 2.0;

    bool wants_ns = (emergency_dir == Direction::North || emergency_dir == Direction::South);
    if (wants_ns && phase_ == SignalPhase::EW_GREEN) {
        // Transition safely through EW_YELLOW and ALL_RED_TO_NS
        phase_ = SignalPhase::EW_YELLOW;
        phase_elapsed_ = 0.0;
    } else if (!wants_ns && phase_ == SignalPhase::NS_GREEN) {
        // Transition safely through NS_YELLOW and ALL_RED_TO_EW
        phase_ = SignalPhase::NS_YELLOW;
        phase_elapsed_ = 0.0;
    }
}

void TrafficSignal::reset() {
    phase_ = SignalPhase::NS_GREEN;
    phase_elapsed_ = 0.0;
    emergency_active_ = false;
    emergency_hold_timer_ = 0.0;
    manual_mode_ = false;
}

double TrafficSignal::current_phase_duration() const {
    switch (phase_) {
        case SignalPhase::NS_GREEN:      return ns_green_;
        case SignalPhase::NS_YELLOW:     return yellow_;
        case SignalPhase::ALL_RED_TO_EW: return all_red_;
        case SignalPhase::EW_GREEN:      return ew_green_;
        case SignalPhase::EW_YELLOW:     return yellow_;
        case SignalPhase::ALL_RED_TO_NS: return all_red_;
    }
    return ns_green_;
}

double TrafficSignal::remaining_in_phase() const {
    return std::max(0.0, current_phase_duration() - phase_elapsed_);
}

SignalColor TrafficSignal::color_for(Direction dir) const {
    bool is_ns = (dir == Direction::North || dir == Direction::South);
    switch (phase_) {
        case SignalPhase::NS_GREEN:
            return is_ns ? SignalColor::Green : SignalColor::Red;
        case SignalPhase::NS_YELLOW:
            return is_ns ? SignalColor::Yellow : SignalColor::Red;
        case SignalPhase::EW_GREEN:
            return is_ns ? SignalColor::Red : SignalColor::Green;
        case SignalPhase::EW_YELLOW:
            return is_ns ? SignalColor::Red : SignalColor::Yellow;
        case SignalPhase::ALL_RED_TO_EW:
        case SignalPhase::ALL_RED_TO_NS:
            return SignalColor::Red;
    }
    return SignalColor::Red;
}

void TrafficSignal::apply_pending_if_any() {
    if (has_pending_timings_) {
        ns_green_ = pending_ns_green_;
        ew_green_ = pending_ew_green_;
        has_pending_timings_ = false;
    }
}

void TrafficSignal::advance_phase() {
    phase_elapsed_ = 0.0;
    switch (phase_) {
        case SignalPhase::NS_GREEN:
            phase_ = SignalPhase::NS_YELLOW;
            break;
        case SignalPhase::NS_YELLOW:
            phase_ = SignalPhase::ALL_RED_TO_EW;
            break;
        case SignalPhase::ALL_RED_TO_EW:
            apply_pending_if_any();
            phase_ = SignalPhase::EW_GREEN;
            break;
        case SignalPhase::EW_GREEN:
            phase_ = SignalPhase::EW_YELLOW;
            break;
        case SignalPhase::EW_YELLOW:
            phase_ = SignalPhase::ALL_RED_TO_NS;
            break;
        case SignalPhase::ALL_RED_TO_NS:
            apply_pending_if_any();
            phase_ = SignalPhase::NS_GREEN;
            break;
    }
}

void TrafficSignal::update(double dt) {
    if (emergency_active_) {
        emergency_hold_timer_ -= dt;
        if (emergency_hold_timer_ <= 0.0) {
            emergency_active_ = false;
        }
    }

    if (manual_mode_) {
        if ((phase_ == SignalPhase::NS_GREEN && manual_target_ == SignalPhase::NS_GREEN) ||
            (phase_ == SignalPhase::EW_GREEN && manual_target_ == SignalPhase::EW_GREEN)) {
            phase_elapsed_ += dt;
            return;
        }
        phase_elapsed_ += dt;
        if (phase_elapsed_ >= current_phase_duration()) {
            advance_phase();
        }
        return;
    }

    if (emergency_active_) {
        bool wants_ns = (emergency_dir_ == Direction::North || emergency_dir_ == Direction::South);
        if ((wants_ns && phase_ == SignalPhase::NS_GREEN) ||
            (!wants_ns && phase_ == SignalPhase::EW_GREEN)) {
            // Hold green safely while emergency vehicle approaches/crosses
            return;
        }
    }

    phase_elapsed_ += dt;
    while (phase_elapsed_ >= current_phase_duration()) {
        double overflow = phase_elapsed_ - current_phase_duration();
        advance_phase();
        phase_elapsed_ = overflow;
    }
}

json::Value TrafficSignal::to_json() const {
    json::Value obj = json::Value::object();
    obj["phase"] = to_string(phase_);
    obj["elapsed"] = phase_elapsed_;
    obj["duration"] = current_phase_duration();
    obj["remaining"] = remaining_in_phase();
    obj["ns_green"] = ns_green_;
    obj["ew_green"] = ew_green_;
    obj["yellow"] = yellow_;
    obj["all_red"] = all_red_;
    obj["cycle_duration"] = cycle_duration();
    obj["manual_mode"] = manual_mode_;
    obj["emergency_active"] = emergency_active_;

    json::Value colors = json::Value::object();
    colors["N"] = to_string(color_for(Direction::North));
    colors["S"] = to_string(color_for(Direction::South));
    colors["E"] = to_string(color_for(Direction::East));
    colors["W"] = to_string(color_for(Direction::West));
    obj["colors"] = colors;
    return obj;
}

} // namespace traffic
