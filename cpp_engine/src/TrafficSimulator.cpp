#include "TrafficSimulator.hpp"

#include <algorithm>
#include <cmath>
#include <limits>

namespace traffic {

namespace {
double dir_cos(double h) { return std::cos(h); }
double dir_sin(double h) { return std::sin(h); }

Direction opposite_dir(Direction d) {
    switch (d) {
        case Direction::North: return Direction::South;
        case Direction::South: return Direction::North;
        case Direction::East:  return Direction::West;
        case Direction::West:  return Direction::East;
    }
    return Direction::South;
}
} // namespace

TrafficSimulator::TrafficSimulator() : rng_(42) {
    SimulationConfig def;
    init(def, false);
}

void TrafficSimulator::init(const SimulationConfig& cfg, bool running) {
    config_ = cfg;
    initialized_ = true;
    running_ = running;
    reset();
}

void TrafficSimulator::reset() {
    sim_time_ = 0.0;
    step_count_ = 0;
    next_vehicle_id_ = 1;
    total_spawned_ = 0;
    total_departed_ = 0;
    departed_wait_sum_ = 0.0;
    departed_travel_sum_ = 0.0;
    departed_stops_sum_ = 0;
    spawn_accumulators_.fill(0.0);
    emergency_spawned_in_wave_ = false;
    next_emergency_time_ = 6.0;
    rng_.seed(config_.seed);

    vehicles_.clear();
    if (config_.scenario == ScenarioType::MultiIntersection) {
        network_.build_multi_intersection_grid(2, 2, 120.0);
    } else {
        network_.build_single_intersection();
    }

    for (auto& inter : network_.intersections()) {
        inter.signal().configure(config_.ns_green, config_.ew_green, config_.yellow_duration, config_.all_red_duration);
        inter.signal().reset();
        inter.reset_stats();
    }
    metrics_.reset();

    // Seed an initial realistic set of vehicles along approaches so simulation starts active
    for (auto& inter : network_.intersections()) {
        for (int i = 0; i < 4; ++i) {
            Direction d = static_cast<Direction>(i);
            if (!network_.is_entry_boundary(inter.id(), d)) continue;
            int init_count = (config_.scenario == ScenarioType::PeakHour) ? 2 : 1;
            for (int k = 0; k < init_count; ++k) {
                int lane = k % inter.lanes_per_dir();
                TurnIntent ti = (lane == 0) ? TurnIntent::Straight : TurnIntent::Right;
                Vehicle v(next_vehicle_id_++, VehicleType::Car, d, ti, lane, inter.id(), 0.0);
                double p = 18.0 + k * 24.0;
                const Lane& ln = inter.road(d).inbound_lane(lane);
                v.set_progress(std::min(ln.length() - 12.0, p));
                v.set_position(ln.point_at(v.progress()));
                v.set_heading(ln.heading());
                vehicles_.push_back(v);
                inter.record_arrival(d);
                total_spawned_++;
            }
        }
    }

    rebuild_lane_indices();
    for (auto& inter : network_.intersections()) {
        inter.update_stats(vehicles_);
    }
    metrics_.compute(vehicles_, network_, sim_time_, total_spawned_, total_departed_,
                     departed_wait_sum_, departed_travel_sum_, departed_stops_sum_);
}

void TrafficSimulator::set_scenario(ScenarioType scenario, double density_scale, unsigned int seed) {
    config_.scenario = scenario;
    if (density_scale > 0.0) config_.density_scale = density_scale;
    if (seed > 0) config_.seed = seed;
    reset();
}

void TrafficSimulator::set_density_scale(double scale) {
    config_.density_scale = std::max(0.1, std::min(4.0, scale));
}

void TrafficSimulator::set_adaptive_mode(bool adaptive) {
    config_.adaptive_mode = adaptive;
}

void TrafficSimulator::apply_signal_timings(const std::string& intersection_id, double ns_green, double ew_green) {
    if (intersection_id == "ALL") {
        for (auto& inter : network_.intersections()) {
            inter.signal().set_pending_timings(ns_green, ew_green);
        }
        return;
    }
    Intersection* inter = network_.find_intersection(intersection_id);
    if (inter) {
        inter->signal().set_pending_timings(ns_green, ew_green);
    }
}

void TrafficSimulator::set_manual_signal(const std::string& intersection_id, bool manual, SignalPhase phase) {
    Intersection* inter = network_.find_intersection(intersection_id);
    if (!inter && !network_.intersections().empty()) {
        inter = &network_.intersections()[0];
    }
    if (inter) {
        inter->signal().set_manual_mode(manual, phase);
    }
}

bool TrafficSimulator::spawn_manual_vehicle(const std::string& intersection_id,
                                            Direction dir,
                                            VehicleType type,
                                            TurnIntent turn,
                                            int lane_index) {
    Intersection* inter = network_.find_intersection(intersection_id);
    if (!inter && !network_.intersections().empty()) {
        inter = &network_.intersections()[0];
    }
    if (!inter) return false;

    int lane = lane_index;
    if (lane < 0 || lane >= inter->lanes_per_dir()) {
        lane = (turn == TurnIntent::Right) ? (inter->lanes_per_dir() - 1) : 0;
    }
    // Enforce lane-turn consistency
    if (lane == 0 && turn == TurnIntent::Right && inter->lanes_per_dir() > 1) lane = 1;
    if (lane == 1 && turn == TurnIntent::Left && inter->lanes_per_dir() > 1) lane = 0;

    if (!can_spawn_in_lane(*inter, dir, lane)) return false;

    Vehicle v(next_vehicle_id_++, type, dir, turn, lane, inter->id(), sim_time_);
    const Lane& ln = inter->road(dir).inbound_lane(lane);
    v.set_progress(1.0);
    v.set_position(ln.point_at(1.0));
    v.set_heading(ln.heading());
    vehicles_.push_back(v);
    inter->record_arrival(dir);
    total_spawned_++;
    rebuild_lane_indices();
    return true;
}

std::array<double, 4> TrafficSimulator::current_arrival_rates() const {
    // Vehicles per second per external entry approach: [N, S, E, W]
    double s = config_.density_scale;
    switch (config_.scenario) {
        case ScenarioType::Normal:
            return {0.16 * s, 0.15 * s, 0.14 * s, 0.14 * s};
        case ScenarioType::PeakHour:
            return {0.38 * s, 0.36 * s, 0.35 * s, 0.34 * s};
        case ScenarioType::Uneven:
            return {0.52 * s, 0.16 * s, 0.09 * s, 0.08 * s};
        case ScenarioType::Emergency:
            return {0.20 * s, 0.18 * s, 0.20 * s, 0.18 * s};
        case ScenarioType::TrafficSurge:
            if (sim_time_ >= 12.0 && sim_time_ <= 42.0) {
                return {0.55 * s, 0.28 * s, 0.48 * s, 0.22 * s};
            }
            return {0.15 * s, 0.14 * s, 0.14 * s, 0.13 * s};
        case ScenarioType::MultiIntersection:
            return {0.26 * s, 0.24 * s, 0.28 * s, 0.22 * s};
    }
    return {0.16 * s, 0.15 * s, 0.14 * s, 0.14 * s};
}

VehicleType TrafficSimulator::sample_vehicle_type() {
    std::uniform_real_distribution<double> u(0.0, 1.0);
    double r = u(rng_);
    if (r < 0.68) return VehicleType::Car;
    if (r < 0.80) return VehicleType::Motorcycle;
    if (r < 0.91) return VehicleType::Truck;
    return VehicleType::Bus;
}

TurnIntent TrafficSimulator::sample_turn_intent(int lane_index) {
    std::uniform_real_distribution<double> u(0.0, 1.0);
    double r = u(rng_);
    if (lane_index == 0) {
        return (r < 0.28) ? TurnIntent::Left : TurnIntent::Straight;
    }
    return (r < 0.30) ? TurnIntent::Right : TurnIntent::Straight;
}

bool TrafficSimulator::can_spawn_in_lane(const Intersection& inter, Direction dir, int lane_index) const {
    const Lane& ln = inter.road(dir).inbound_lane(lane_index);
    for (int vid : ln.vehicle_ids()) {
        for (const auto& v : vehicles_) {
            if (v.id() == vid) {
                if (v.progress() < v.length() + 6.0) {
                    return false;
                }
                break;
            }
        }
    }
    return true;
}

void TrafficSimulator::handle_arrivals(double dt) {
    auto rates = current_arrival_rates();

    // Emergency scenario scheduled arrival wave
    if (config_.scenario == ScenarioType::Emergency && sim_time_ >= next_emergency_time_) {
        if (!network_.intersections().empty()) {
            const auto& first_inter = network_.intersections()[0];
            Direction emer_dir = (static_cast<int>(next_emergency_time_) % 2 == 0)
                                     ? Direction::East
                                     : Direction::North;
            if (can_spawn_in_lane(first_inter, emer_dir, 0)) {
                spawn_manual_vehicle(first_inter.id(), emer_dir, VehicleType::Emergency, TurnIntent::Straight, 0);
                next_emergency_time_ += 28.0;
            }
        }
    }

    std::uniform_real_distribution<double> jitter(0.75, 1.25);
    for (auto& inter : network_.intersections()) {
        for (int i = 0; i < 4; ++i) {
            Direction d = static_cast<Direction>(i);
            if (!network_.is_entry_boundary(inter.id(), d)) continue;
            spawn_accumulators_[i] += rates[i] * dt * jitter(rng_);
            if (spawn_accumulators_[i] >= 1.0) {
                int lane = (rng_() % 2 == 0) ? 0 : (inter.lanes_per_dir() - 1);
                if (!can_spawn_in_lane(inter, d, lane)) {
                    lane = 1 - lane;
                }
                if (lane >= 0 && lane < inter.lanes_per_dir() && can_spawn_in_lane(inter, d, lane)) {
                    VehicleType vt = sample_vehicle_type();
                    TurnIntent ti = sample_turn_intent(lane);
                    Vehicle v(next_vehicle_id_++, vt, d, ti, lane, inter.id(), sim_time_);
                    const Lane& ln = inter.road(d).inbound_lane(lane);
                    v.set_progress(1.0);
                    v.set_position(ln.point_at(1.0));
                    v.set_heading(ln.heading());
                    vehicles_.push_back(v);
                    inter.record_arrival(d);
                    total_spawned_++;
                    spawn_accumulators_[i] -= 1.0;
                } else {
                    // Cap accumulator when approach is full
                    spawn_accumulators_[i] = std::min(spawn_accumulators_[i], 1.5);
                }
            }
        }
    }
}

void TrafficSimulator::rebuild_lane_indices() {
    for (auto& inter : network_.intersections()) {
        for (int i = 0; i < 4; ++i) {
            Road& r = inter.road(static_cast<Direction>(i));
            for (auto& ln : r.inbound_lanes()) ln.clear_vehicles();
            for (auto& ln : r.outbound_lanes()) ln.clear_vehicles();
        }
    }

    for (const auto& v : vehicles_) {
        if (v.has_exited() || v.is_in_intersection()) continue;
        Intersection* inter = network_.find_intersection(v.intersection_id());
        if (!inter) continue;
        Road& r = inter->road(v.direction());
        if (!v.has_cleared_intersection()) {
            if (v.lane_index() >= 0 && v.lane_index() < r.lanes_per_dir()) {
                r.inbound_lane(v.lane_index()).add_vehicle_id(v.id());
            }
        } else {
            if (v.lane_index() >= 0 && v.lane_index() < r.lanes_per_dir()) {
                r.outbound_lane(v.lane_index()).add_vehicle_id(v.id());
            }
        }
    }
}

double TrafficSimulator::compute_idm_accel(const Vehicle& v, double gap, double lead_speed) const {
    constexpr double s0 = 2.4; // Minimum standstill gap (m)
    constexpr double T = 1.3;  // Desired time headway (s)
    double v0 = v.max_speed();
    double a_max = v.max_accel();
    double b = v.comf_decel();

    double free_term = 1.0 - std::pow(std::max(0.0, v.speed()) / v0, 4.0);
    double int_term = 0.0;
    if (gap < 1000.0) {
        double safe_gap = std::max(0.3, gap);
        double dv = v.speed() - lead_speed;
        double s_star = s0 + std::max(0.0, v.speed() * T + (v.speed() * dv) / (2.0 * std::sqrt(a_max * b)));
        int_term = std::pow(s_star / safe_gap, 2.0);
    }

    double accel = a_max * (free_term - int_term);
    return std::max(-8.0, std::min(a_max, accel));
}

void TrafficSimulator::check_emergency_preemption() {
    for (auto& inter : network_.intersections()) {
        for (const auto& v : vehicles_) {
            if (v.type() == VehicleType::Emergency &&
                v.intersection_id() == inter.id() &&
                !v.has_cleared_intersection() &&
                !v.has_exited()) {
                double dist = inter.road(v.direction()).inbound_lane(v.lane_index()).length() - v.progress();
                if (dist <= 75.0) {
                    inter.signal().request_emergency_priority(v.direction());
                    break;
                }
            }
        }
    }
}

void TrafficSimulator::update_physics(double dt) {
    // Helper to look up vehicle index by id
    auto find_idx = [&](int vid) -> int {
        for (size_t i = 0; i < vehicles_.size(); ++i) {
            if (vehicles_[i].id() == vid) return static_cast<int>(i);
        }
        return -1;
    };

    // 1. Update vehicles on inbound and outbound lanes in leader-to-follower order
    for (auto& inter : network_.intersections()) {
        for (int dir_i = 0; dir_i < 4; ++dir_i) {
            Direction d = static_cast<Direction>(dir_i);
            Road& r = inter.road(d);
            SignalColor sig_color = inter.signal().color_for(d);

            // Outbound lanes first
            for (auto& out_ln : r.outbound_lanes()) {
                std::vector<int> ids = out_ln.vehicle_ids();
                std::sort(ids.begin(), ids.end(), [&](int a, int b) {
                    int ia = find_idx(a), ib = find_idx(b);
                    if (ia < 0 || ib < 0) return ia > ib;
                    return vehicles_[ia].progress() > vehicles_[ib].progress();
                });

                for (size_t k = 0; k < ids.size(); ++k) {
                    int idx = find_idx(ids[k]);
                    if (idx < 0) continue;
                    Vehicle& v = vehicles_[idx];

                    double gap = 1e6;
                    double lead_spd = v.max_speed();
                    double max_prog = out_ln.length() + 50.0;

                    if (k > 0) {
                        int lead_idx = find_idx(ids[k - 1]);
                        if (lead_idx >= 0) {
                            const Vehicle& lead = vehicles_[lead_idx];
                            gap = (lead.progress() - lead.length()) - v.progress();
                            lead_spd = lead.speed();
                            max_prog = lead.progress() - lead.length() - 1.5;
                        }
                    } else {
                        // Front-most vehicle on outbound lane: if connected to downstream intersection,
                        // check downstream inbound lane tail gap so spillback prevents overlap across boundary.
                        const std::string& next_inter_id = inter.downstream(d);
                        if (!next_inter_id.empty()) {
                            const Intersection* next_inter = network_.find_intersection(next_inter_id);
                            if (next_inter && out_ln.index() < next_inter->lanes_per_dir()) {
                                const Lane& next_in = next_inter->road(d).inbound_lane(out_ln.index());
                                for (int nv_id : next_in.vehicle_ids()) {
                                    int nvi = find_idx(nv_id);
                                    if (nvi >= 0) {
                                        double ds_gap = (out_ln.length() - v.progress()) + (vehicles_[nvi].progress() - vehicles_[nvi].length());
                                        if (ds_gap < gap) {
                                            gap = std::max(0.1, ds_gap);
                                            lead_spd = vehicles_[nvi].speed();
                                            max_prog = std::min(max_prog, out_ln.length() + vehicles_[nvi].progress() - vehicles_[nvi].length() - 1.5);
                                        }
                                    }
                                }
                            }
                        }
                    }

                    double accel = compute_idm_accel(v, gap, lead_spd);
                    double next_v = std::max(0.0, std::min(v.max_speed(), v.speed() + accel * dt));
                    double next_p = std::min(max_prog, v.progress() + 0.5 * (v.speed() + next_v) * dt);
                    if (next_p <= v.progress() + 1e-4 && gap < 5.0) next_v = 0.0;

                    v.set_acceleration(accel);
                    v.set_speed(next_v);
                    v.set_progress(next_p);
                    v.set_position(out_ln.point_at(next_p));
                    v.set_heading(out_ln.heading());
                    v.set_state(next_v < 0.8 ? VehicleState::Slowing : VehicleState::Moving);
                    v.accumulate_time(dt, false);

                    if (next_p >= out_ln.length()) {
                        const std::string& next_inter_id = inter.downstream(d);
                        Intersection* next_inter = next_inter_id.empty() ? nullptr : network_.find_intersection(next_inter_id);
                        if (next_inter) {
                            double carry = std::max(0.1, next_p - out_ln.length());
                            int in_lane = std::min(v.lane_index(), next_inter->lanes_per_dir() - 1);
                            v.set_intersection_id(next_inter_id);
                            v.set_cleared_intersection(false);
                            v.set_in_intersection(false);
                            v.set_lane_index(in_lane);
                            v.set_turn_intent(sample_turn_intent(in_lane));
                            v.set_progress(carry);
                            const Lane& next_in = next_inter->road(d).inbound_lane(in_lane);
                            v.set_position(next_in.point_at(carry));
                            v.set_heading(next_in.heading());
                            next_inter->record_arrival(d);
                        } else {
                            v.set_state(VehicleState::Exited);
                        }
                    }
                }
            }

            // Inbound lanes
            for (auto& in_ln : r.inbound_lanes()) {
                std::vector<int> ids = in_ln.vehicle_ids();
                std::sort(ids.begin(), ids.end(), [&](int a, int b) {
                    int ia = find_idx(a), ib = find_idx(b);
                    if (ia < 0 || ib < 0) return ia > ib;
                    return vehicles_[ia].progress() > vehicles_[ib].progress();
                });

                for (size_t k = 0; k < ids.size(); ++k) {
                    int idx = find_idx(ids[k]);
                    if (idx < 0) continue;
                    Vehicle& v = vehicles_[idx];

                    double gap = 1e6;
                    double lead_spd = v.max_speed();
                    double max_prog = in_ln.length() + 50.0;

                    if (k > 0) {
                        int lead_idx = find_idx(ids[k - 1]);
                        if (lead_idx >= 0) {
                            const Vehicle& lead = vehicles_[lead_idx];
                            gap = (lead.progress() - lead.length()) - v.progress();
                            lead_spd = lead.speed();
                            max_prog = lead.progress() - lead.length() - 1.5;
                        }
                    }

                    // Signal stop line check
                    double dist_to_stop = in_ln.length() - v.progress();
                    bool must_stop_for_signal = false;
                    if (sig_color == SignalColor::Red) {
                        must_stop_for_signal = true;
                    } else if (sig_color == SignalColor::Yellow) {
                        double stopping_dist = (v.speed() * v.speed()) / (2.0 * v.comf_decel()) + 1.2;
                        if (dist_to_stop >= stopping_dist * 0.85) {
                            must_stop_for_signal = true;
                        }
                    }

                    // Anti-gridlock check: verify space on destination exit lane when close to stop line
                    if (!must_stop_for_signal && dist_to_stop < 8.0 && v.type() != VehicleType::Emergency) {
                        Direction exit_d = v.exit_direction();
                        int exit_lane_idx = (v.turn_intent() == TurnIntent::Left)
                                                ? 0
                                                : ((v.turn_intent() == TurnIntent::Right)
                                                       ? (inter.lanes_per_dir() - 1)
                                                       : v.lane_index());
                        const std::string& next_id = inter.downstream(exit_d);
                        const Lane* target_ln = nullptr;
                        if (!next_id.empty()) {
                            const Intersection* next_inter = network_.find_intersection(next_id);
                            if (next_inter) {
                                target_ln = &next_inter->road(exit_d).inbound_lane(exit_lane_idx);
                            }
                        } else {
                            target_ln = &inter.road(exit_d).outbound_lane(exit_lane_idx);
                        }
                        if (target_ln) {
                            double min_p = target_ln->length();
                            for (int tv_id : target_ln->vehicle_ids()) {
                                int ti = find_idx(tv_id);
                                if (ti >= 0) {
                                    min_p = std::min(min_p, vehicles_[ti].progress() - vehicles_[ti].length());
                                }
                            }
                            if (min_p < v.length() + 2.0) {
                                must_stop_for_signal = true;
                            }
                        }
                    }

                    // Left-turn yield check vs oncoming straight vehicles inside or near box
                    if (!must_stop_for_signal &&
                        v.turn_intent() == TurnIntent::Left &&
                        dist_to_stop < 4.5 &&
                        v.type() != VehicleType::Emergency &&
                        v.waiting_time() < 6.0) {
                        Direction opp = opposite_dir(d);
                        for (const auto& other : vehicles_) {
                            if (other.intersection_id() == inter.id() &&
                                other.direction() == opp &&
                                other.turn_intent() == TurnIntent::Straight &&
                                !other.has_cleared_intersection() &&
                                !other.has_exited()) {
                                if (other.is_in_intersection()) {
                                    must_stop_for_signal = true;
                                    break;
                                }
                                double opp_dist = inter.road(opp).inbound_lane(other.lane_index()).length() - other.progress();
                                if (opp_dist < 14.0 && other.speed() > 3.0) {
                                    must_stop_for_signal = true;
                                    break;
                                }
                            }
                        }
                    }

                    if (must_stop_for_signal) {
                        double stop_target = in_ln.length() - 0.6;
                        double stop_gap = stop_target - v.progress();
                        if (stop_gap < gap) {
                            gap = std::max(0.05, stop_gap);
                            lead_spd = 0.0;
                            max_prog = std::min(max_prog, in_ln.length() - 0.4);
                        }
                    }

                    double accel = compute_idm_accel(v, gap, lead_spd);
                    double next_v = std::max(0.0, std::min(v.max_speed(), v.speed() + accel * dt));
                    double next_p = std::min(max_prog, v.progress() + 0.5 * (v.speed() + next_v) * dt);
                    if (next_p <= v.progress() + 1e-4 && gap < 5.0) {
                        next_v = 0.0;
                    }

                    v.set_acceleration(accel);
                    v.set_speed(next_v);
                    v.set_progress(next_p);

                    if (next_p >= in_ln.length() && !must_stop_for_signal) {
                        v.set_in_intersection(true);
                        v.set_bezier_u(0.0);
                        v.set_state(VehicleState::Crossing);
                        BezierCurve c = inter.build_turn_curve(d, v.lane_index(), v.turn_intent());
                        v.set_position(c.eval(0.0));
                        Vec2 tang = c.tangent(0.0);
                        v.set_heading(std::atan2(tang.y, tang.x));
                        v.accumulate_time(dt, false);
                    } else {
                        v.set_position(in_ln.point_at(next_p));
                        v.set_heading(in_ln.heading());
                        bool is_queued = (next_v < 0.8 && dist_to_stop < 85.0);
                        if (is_queued) {
                            v.set_state(VehicleState::Queued);
                        } else if (accel < -0.5) {
                            v.set_state(VehicleState::Slowing);
                        } else {
                            v.set_state(VehicleState::Moving);
                        }
                        v.accumulate_time(dt, is_queued);
                    }
                }
            }
        }
    }

    // 2. Update vehicles crossing inside intersections
    for (auto& v : vehicles_) {
        if (!v.is_in_intersection() || v.has_exited()) continue;
        Intersection* inter = network_.find_intersection(v.intersection_id());
        if (!inter) continue;

        BezierCurve curve = inter->build_turn_curve(v.direction(), v.lane_index(), v.turn_intent());

        // Check Euclidean proximity to any vehicle directly ahead inside the intersection
        double gap = 1e6;
        double lead_spd = v.max_speed();
        double hx = dir_cos(v.heading());
        double hy = dir_sin(v.heading());

        for (const auto& other : vehicles_) {
            if (other.id() == v.id() || other.has_exited()) continue;
            if (!other.is_in_intersection() && !other.has_cleared_intersection()) continue;
            double dx = other.position().x - v.position().x;
            double dy = other.position().y - v.position().y;
            double dist = std::hypot(dx, dy);
            if (dist > 0.1 && dist < 14.0) {
                double fwd_proj = (dx * hx + dy * hy) / dist;
                double lat_proj = std::abs(-dx * hy + dy * hx);
                if (fwd_proj > 0.55 && lat_proj < (v.width() + other.width()) * 0.65) {
                    double clear_gap = dist - 0.5 * (v.length() + other.length());
                    if (clear_gap < gap) {
                        gap = std::max(0.2, clear_gap);
                        lead_spd = other.speed();
                    }
                }
            }
        }

        double accel = compute_idm_accel(v, gap, lead_spd);
        double next_v = std::max(1.5, std::min(v.max_speed(), v.speed() + accel * dt));
        if (gap < 1.2) next_v = std::min(next_v, 0.5);
        double ds = 0.5 * (v.speed() + next_v) * dt;
        double du = ds / curve.approx_length;
        double next_u = v.bezier_u() + du;

        v.set_acceleration(accel);
        v.set_speed(next_v);
        v.accumulate_time(dt, next_v < 0.8);

        if (next_u >= 1.0) {
            double overshoot = (next_u - 1.0) * curve.approx_length;
            Direction exit_d = v.exit_direction();
            int exit_lane = (v.turn_intent() == TurnIntent::Left)
                                ? 0
                                : ((v.turn_intent() == TurnIntent::Right)
                                       ? (inter->lanes_per_dir() - 1)
                                       : v.lane_index());
            inter->record_departure(exit_d);

            v.set_direction(exit_d);
            v.set_lane_index(exit_lane);
            v.set_in_intersection(false);
            v.set_cleared_intersection(true);
            v.set_progress(std::max(0.0, overshoot));
            const Lane& out_ln = inter->road(exit_d).outbound_lane(exit_lane);
            v.set_position(out_ln.point_at(v.progress()));
            v.set_heading(out_ln.heading());
            v.set_state(VehicleState::Moving);
        } else {
            v.set_bezier_u(next_u);
            v.set_position(curve.eval(next_u));
            Vec2 tang = curve.tangent(next_u);
            v.set_heading(std::atan2(tang.y, tang.x));
            v.set_state(VehicleState::Crossing);
        }
    }

    // 3. Collect departed vehicle totals and prune exited vehicles
    for (const auto& v : vehicles_) {
        if (v.has_exited()) {
            total_departed_++;
            departed_wait_sum_ += v.waiting_time();
            departed_travel_sum_ += v.total_travel_time();
            departed_stops_sum_ += v.stops();
        }
    }
    vehicles_.erase(
        std::remove_if(vehicles_.begin(), vehicles_.end(),
                       [](const Vehicle& v) { return v.has_exited(); }),
        vehicles_.end());
}

void TrafficSimulator::step(double dt, int steps) {
    if (!initialized_) {
        SimulationConfig cfg;
        init(cfg, true);
    }
    double clamped_dt = std::max(0.01, std::min(0.25, dt));
    int count = std::max(1, steps);

    for (int s = 0; s < count; ++s) {
        sim_time_ += clamped_dt;
        step_count_++;

        check_emergency_preemption();
        for (auto& inter : network_.intersections()) {
            inter.signal().update(clamped_dt);
        }

        handle_arrivals(clamped_dt);
        rebuild_lane_indices();
        update_physics(clamped_dt);
        rebuild_lane_indices();
    }

    for (auto& inter : network_.intersections()) {
        inter.update_stats(vehicles_);
    }
    metrics_.compute(vehicles_, network_, sim_time_, total_spawned_, total_departed_,
                     departed_wait_sum_, departed_travel_sum_, departed_stops_sum_);
}

json::Value TrafficSimulator::state_json() const {
    json::Value out = json::Value::object();
    out["ok"] = true;
    out["engine_phase"] = 2;
    out["initialized"] = initialized_;
    out["running"] = running_;
    out["sim_time"] = sim_time_;
    out["step_count"] = step_count_;
    out["scenario"] = to_string(config_.scenario);
    out["seed"] = static_cast<int64_t>(config_.seed);
    out["density_scale"] = config_.density_scale;
    out["adaptive_mode"] = config_.adaptive_mode;

    json::Value veh_arr = json::Value::array();
    for (const auto& v : vehicles_) {
        veh_arr.push_back(v.to_json());
    }
    out["vehicles"] = veh_arr;

    json::Value inter_arr = json::Value::array();
    for (const auto& inter : network_.intersections()) {
        inter_arr.push_back(inter.to_json());
    }
    out["intersections"] = inter_arr;
    out["geometry"] = network_.geometry_json();
    out["metrics"] = metrics_.to_json();
    return out;
}

} // namespace traffic
