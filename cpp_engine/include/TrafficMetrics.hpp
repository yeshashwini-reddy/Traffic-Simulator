#pragma once

#include "TrafficNetwork.hpp"
#include "Vehicle.hpp"
#include "json_lite.hpp"

#include <array>
#include <string>
#include <vector>

namespace traffic {

class TrafficMetrics {
public:
    TrafficMetrics() = default;

    void reset();
    void compute(const std::vector<Vehicle>& vehicles,
                 const TrafficNetwork& network,
                 double sim_time,
                 int total_spawned,
                 int total_departed,
                 double departed_wait_sum,
                 double departed_travel_sum,
                 int departed_stops_sum);

    int total_vehicles() const { return active_vehicles_; }
    int waiting_vehicles() const { return waiting_vehicles_; }
    double avg_speed() const { return avg_speed_; }
    double avg_waiting_time() const { return avg_waiting_time_; }
    double total_delay() const { return total_delay_; }
    double traffic_density() const { return traffic_density_; }
    int max_queue_length() const { return max_queue_length_; }
    int throughput() const { return total_departed_; }
    int total_stops() const { return total_stops_; }
    const std::string& congestion_status() const { return congestion_status_; }

    const std::array<int, 4>& direction_counts() const { return dir_counts_; }
    const std::array<double, 4>& direction_speeds() const { return dir_speeds_; }
    const std::array<double, 4>& direction_waits() const { return dir_waits_; }
    const std::array<double, 4>& direction_densities() const { return dir_densities_; }
    const std::array<int, 4>& direction_queues() const { return dir_queues_; }

    json::Value to_json() const;

private:
    double sim_time_ = 0.0;
    int active_vehicles_ = 0;
    int active_intersections_ = 1;
    int waiting_vehicles_ = 0;
    double avg_speed_ = 0.0;
    double avg_waiting_time_ = 0.0;
    double total_delay_ = 0.0;
    double traffic_density_ = 0.0;
    int max_queue_length_ = 0;
    int total_spawned_ = 0;
    int total_departed_ = 0;
    int total_stops_ = 0;
    std::string congestion_status_ = "Low";

    std::array<int, 4> dir_counts_{0, 0, 0, 0};
    std::array<double, 4> dir_speeds_{0.0, 0.0, 0.0, 0.0};
    std::array<double, 4> dir_waits_{0.0, 0.0, 0.0, 0.0};
    std::array<double, 4> dir_densities_{0.0, 0.0, 0.0, 0.0};
    std::array<int, 4> dir_queues_{0, 0, 0, 0};
};

} // namespace traffic
