#pragma once

#include "TrafficMetrics.hpp"
#include "TrafficNetwork.hpp"
#include "TrafficTypes.hpp"
#include "Vehicle.hpp"
#include "json_lite.hpp"

#include <array>
#include <random>
#include <string>
#include <vector>

namespace traffic {

struct SimulationConfig {
    ScenarioType scenario = ScenarioType::Normal;
    unsigned int seed = 42;
    double density_scale = 1.0;
    bool adaptive_mode = false;
    double ns_green = 24.0;
    double ew_green = 24.0;
    double yellow_duration = 3.0;
    double all_red_duration = 2.0;
};

class TrafficSimulator {
public:
    TrafficSimulator();

    void init(const SimulationConfig& cfg, bool running = false);
    void reset();
    void set_running(bool r) { running_ = r; }
    bool is_running() const { return running_; }

    void set_scenario(ScenarioType scenario, double density_scale, unsigned int seed);
    void set_density_scale(double scale);
    void set_adaptive_mode(bool adaptive);
    void apply_signal_timings(const std::string& intersection_id, double ns_green, double ew_green);
    void set_manual_signal(const std::string& intersection_id, bool manual, SignalPhase phase);

    bool spawn_manual_vehicle(const std::string& intersection_id,
                              Direction dir,
                              VehicleType type,
                              TurnIntent turn,
                              int lane_index = -1);

    void step(double dt, int steps = 1);

    double sim_time() const { return sim_time_; }
    int step_count() const { return step_count_; }
    const SimulationConfig& config() const { return config_; }
    const TrafficNetwork& network() const { return network_; }
    const std::vector<Vehicle>& vehicles() const { return vehicles_; }
    const TrafficMetrics& metrics() const { return metrics_; }

    json::Value state_json() const;
    json::Value metrics_json() const { return metrics_.to_json(); }

private:
    SimulationConfig config_;
    TrafficNetwork network_;
    std::vector<Vehicle> vehicles_;
    TrafficMetrics metrics_;

    bool initialized_ = false;
    bool running_ = false;
    double sim_time_ = 0.0;
    int step_count_ = 0;
    int next_vehicle_id_ = 1;

    int total_spawned_ = 0;
    int total_departed_ = 0;
    double departed_wait_sum_ = 0.0;
    double departed_travel_sum_ = 0.0;
    int departed_stops_sum_ = 0;

    std::mt19937 rng_;
    std::array<double, 4> spawn_accumulators_{0.0, 0.0, 0.0, 0.0};
    bool emergency_spawned_in_wave_ = false;
    double next_emergency_time_ = 8.0;

    std::array<double, 4> current_arrival_rates() const;
    VehicleType sample_vehicle_type();
    TurnIntent sample_turn_intent(int lane_index);
    bool can_spawn_in_lane(const Intersection& inter, Direction dir, int lane_index) const;
    void handle_arrivals(double dt);
    void rebuild_lane_indices();
    void update_physics(double dt);
    double compute_idm_accel(const Vehicle& v, double gap, double lead_speed) const;
    void check_emergency_preemption();
};

} // namespace traffic
