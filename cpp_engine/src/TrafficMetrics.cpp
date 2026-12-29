#include "TrafficMetrics.hpp"

#include <algorithm>

namespace traffic {

void TrafficMetrics::reset() {
    sim_time_ = 0.0;
    active_vehicles_ = 0;
    active_intersections_ = 1;
    waiting_vehicles_ = 0;
    avg_speed_ = 0.0;
    avg_waiting_time_ = 0.0;
    total_delay_ = 0.0;
    traffic_density_ = 0.0;
    max_queue_length_ = 0;
    total_spawned_ = 0;
    total_departed_ = 0;
    total_stops_ = 0;
    congestion_status_ = "Low";
    dir_counts_.fill(0);
    dir_speeds_.fill(0.0);
    dir_waits_.fill(0.0);
    dir_densities_.fill(0.0);
    dir_queues_.fill(0);
}

void TrafficMetrics::compute(const std::vector<Vehicle>& vehicles,
                           const TrafficNetwork& network,
                           double sim_time,
                           int total_spawned,
                           int total_departed,
                           double departed_wait_sum,
                           double departed_travel_sum,
                           int departed_stops_sum) {
    sim_time_ = sim_time;
    active_intersections_ = network.count_intersections();
    total_spawned_ = total_spawned;
    total_departed_ = total_departed;

    active_vehicles_ = 0;
    waiting_vehicles_ = 0;
    double speed_sum = 0.0;
    double active_wait_sum = 0.0;
    int active_stops_sum = 0;

    dir_counts_.fill(0);
    dir_queues_.fill(0);
    std::array<double, 4> dir_speed_sums{0.0, 0.0, 0.0, 0.0};
    std::array<double, 4> dir_wait_sums{0.0, 0.0, 0.0, 0.0};

    for (const auto& v : vehicles) {
        if (v.has_exited()) continue;
        active_vehicles_++;
        speed_sum += v.speed();
        active_wait_sum += v.waiting_time();
        active_stops_sum += v.stops();

        bool waiting = (v.state() == VehicleState::Queued || (v.speed() < 0.8 && !v.has_cleared_intersection()));
        if (waiting) waiting_vehicles_++;

        int d = static_cast<int>(v.direction());
        dir_counts_[d]++;
        dir_speed_sums[d] += v.speed();
        dir_wait_sums[d] += v.waiting_time();
        if (waiting) dir_queues_[d]++;
    }

    avg_speed_ = active_vehicles_ > 0 ? (speed_sum / active_vehicles_) : 0.0;
    int seen_count = active_vehicles_ + total_departed_;
    double cumulative_wait = active_wait_sum + departed_wait_sum;
    total_delay_ = cumulative_wait;
    avg_waiting_time_ = seen_count > 0 ? (cumulative_wait / seen_count) : 0.0;
    total_stops_ = active_stops_sum + departed_stops_sum;
    (void)departed_travel_sum;

    max_queue_length_ = 0;
    double density_sum = 0.0;
    dir_densities_.fill(0.0);

    for (const auto& inter : network.intersections()) {
        for (int i = 0; i < 4; ++i) {
            Direction d = static_cast<Direction>(i);
            max_queue_length_ = std::max(max_queue_length_, inter.dir_queue_length(d));
            dir_densities_[i] += inter.dir_density(d);
        }
        density_sum += inter.avg_density();
    }

    int inter_cnt = std::max(1, active_intersections_);
    traffic_density_ = density_sum / inter_cnt;
    for (int i = 0; i < 4; ++i) {
        dir_densities_[i] /= inter_cnt;
        dir_speeds_[i] = dir_counts_[i] > 0 ? (dir_speed_sums[i] / dir_counts_[i]) : 0.0;
        dir_waits_[i] = dir_counts_[i] > 0 ? (dir_wait_sums[i] / dir_counts_[i]) : 0.0;
    }

    if (traffic_density_ >= 55.0 || max_queue_length_ >= 10) {
        congestion_status_ = "Severe";
    } else if (traffic_density_ >= 32.0 || max_queue_length_ >= 6) {
        congestion_status_ = "High";
    } else if (traffic_density_ >= 15.0 || waiting_vehicles_ >= 4) {
        congestion_status_ = "Moderate";
    } else {
        congestion_status_ = "Low";
    }
}

json::Value TrafficMetrics::to_json() const {
    json::Value obj = json::Value::object();
    obj["sim_time"] = sim_time_;
    obj["total_vehicles"] = active_vehicles_;
    obj["active_intersections"] = active_intersections_;
    obj["avg_speed"] = avg_speed_;
    obj["avg_waiting_time"] = avg_waiting_time_;
    obj["total_delay"] = total_delay_;
    obj["waiting_vehicles"] = waiting_vehicles_;
    obj["traffic_density"] = traffic_density_;
    obj["max_queue_length"] = max_queue_length_;
    obj["throughput"] = total_departed_;
    obj["total_spawned"] = total_spawned_;
    obj["total_stops"] = total_stops_;
    obj["congestion_status"] = congestion_status_;

    auto to_int_arr = [](const std::array<int, 4>& a) {
        json::Value arr = json::Value::array();
        for (int v : a) arr.push_back(v);
        return arr;
    };
    auto to_dbl_arr = [](const std::array<double, 4>& a) {
        json::Value arr = json::Value::array();
        for (double v : a) arr.push_back(v);
        return arr;
    };

    obj["direction_counts"] = to_int_arr(dir_counts_);
    obj["direction_speeds"] = to_dbl_arr(dir_speeds_);
    obj["direction_waits"] = to_dbl_arr(dir_waits_);
    obj["direction_densities"] = to_dbl_arr(dir_densities_);
    obj["direction_queues"] = to_int_arr(dir_queues_);
    return obj;
}

} // namespace traffic
