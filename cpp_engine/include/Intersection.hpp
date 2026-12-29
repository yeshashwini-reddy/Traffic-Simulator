#pragma once

#include "Road.hpp"
#include "TrafficSignal.hpp"
#include "TrafficTypes.hpp"
#include "json_lite.hpp"

#include <array>
#include <string>
#include <vector>

namespace traffic {

struct BezierCurve {
    Vec2 p0{};
    Vec2 p1{};
    Vec2 p2{};
    double approx_length = 20.0;

    Vec2 eval(double u) const;
    Vec2 tangent(double u) const;
    void compute_length();
};

class Intersection {
public:
    Intersection() = default;
    Intersection(const std::string& id,
                 Vec2 center,
                 double approach_length = 90.0,
                 double box_half = 10.0,
                 double lane_width = 3.6,
                 int lanes_per_dir = 2);

    const std::string& id() const { return id_; }
    Vec2 center() const { return center_; }
    double approach_length() const { return approach_length_; }
    double box_half() const { return box_half_; }
    double lane_width() const { return lane_width_; }
    int lanes_per_dir() const { return lanes_per_dir_; }

    TrafficSignal& signal() { return signal_; }
    const TrafficSignal& signal() const { return signal_; }

    Road& road(Direction d) { return roads_[static_cast<int>(d)]; }
    const Road& road(Direction d) const { return roads_[static_cast<int>(d)]; }

    void set_downstream(Direction exit_dir, const std::string& target_intersection_id) {
        downstream_ids_[static_cast<int>(exit_dir)] = target_intersection_id;
    }
    const std::string& downstream(Direction exit_dir) const {
        return downstream_ids_[static_cast<int>(exit_dir)];
    }

    BezierCurve build_turn_curve(Direction in_dir, int in_lane, TurnIntent turn) const;

    void reset_stats();
    void update_stats(const std::vector<Vehicle>& vehicles);

    int dir_vehicle_count(Direction d) const { return dir_counts_[static_cast<int>(d)]; }
    int dir_queue_length(Direction d) const { return dir_queues_[static_cast<int>(d)]; }
    double dir_avg_wait(Direction d) const { return dir_waits_[static_cast<int>(d)]; }
    double dir_density(Direction d) const { return dir_densities_[static_cast<int>(d)]; }
    int total_vehicles() const;
    int total_queue() const;
    double avg_waiting_time() const;
    double avg_density() const;

    void record_arrival(Direction d) { arrivals_[static_cast<int>(d)]++; }
    void record_departure(Direction d) { departures_[static_cast<int>(d)]++; }
    int total_arrivals() const;
    int total_departures() const;

    json::Value to_json() const;

private:
    std::string id_ = "INT-0";
    Vec2 center_{0.0, 0.0};
    double approach_length_ = 90.0;
    double box_half_ = 10.0;
    double lane_width_ = 3.6;
    int lanes_per_dir_ = 2;

    TrafficSignal signal_;
    std::array<Road, 4> roads_;
    std::array<std::string, 4> downstream_ids_{"", "", "", ""};

    std::array<int, 4> dir_counts_{0, 0, 0, 0};
    std::array<int, 4> dir_queues_{0, 0, 0, 0};
    std::array<double, 4> dir_waits_{0.0, 0.0, 0.0, 0.0};
    std::array<double, 4> dir_densities_{0.0, 0.0, 0.0, 0.0};
    std::array<int, 4> arrivals_{0, 0, 0, 0};
    std::array<int, 4> departures_{0, 0, 0, 0};
};

} // namespace traffic
