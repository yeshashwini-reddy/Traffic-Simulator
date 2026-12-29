#include "Intersection.hpp"

#include <algorithm>
#include <cmath>
#include <numeric>

namespace traffic {

namespace {
Vec2 dir_fwd(Direction d) {
    switch (d) {
        case Direction::North: return {0.0, -1.0};
        case Direction::South: return {0.0, 1.0};
        case Direction::East:  return {1.0, 0.0};
        case Direction::West:  return {-1.0, 0.0};
    }
    return {0.0, -1.0};
}

Direction turn_exit_dir(Direction in_dir, TurnIntent turn) {
    if (turn == TurnIntent::Straight) return in_dir;
    if (turn == TurnIntent::Left) {
        switch (in_dir) {
            case Direction::North: return Direction::West;
            case Direction::West:  return Direction::South;
            case Direction::South: return Direction::East;
            case Direction::East:  return Direction::North;
        }
    }
    switch (in_dir) {
        case Direction::North: return Direction::East;
        case Direction::East:  return Direction::South;
        case Direction::South: return Direction::West;
        case Direction::West:  return Direction::North;
    }
    return in_dir;
}
} // namespace

Vec2 BezierCurve::eval(double u) const {
    double t = std::max(0.0, std::min(1.0, u));
    double omt = 1.0 - t;
    return {
        omt * omt * p0.x + 2.0 * omt * t * p1.x + t * t * p2.x,
        omt * omt * p0.y + 2.0 * omt * t * p1.y + t * t * p2.y
    };
}

Vec2 BezierCurve::tangent(double u) const {
    double t = std::max(0.0, std::min(1.0, u));
    double omt = 1.0 - t;
    return {
        2.0 * omt * (p1.x - p0.x) + 2.0 * t * (p2.x - p1.x),
        2.0 * omt * (p1.y - p0.y) + 2.0 * t * (p2.y - p1.y)
    };
}

void BezierCurve::compute_length() {
    constexpr int N = 16;
    double len = 0.0;
    Vec2 prev = p0;
    for (int i = 1; i <= N; ++i) {
        Vec2 cur = eval(static_cast<double>(i) / N);
        len += std::hypot(cur.x - prev.x, cur.y - prev.y);
        prev = cur;
    }
    approx_length = std::max(1.0, len);
}

Intersection::Intersection(const std::string& id,
                           Vec2 center,
                           double approach_length,
                           double box_half,
                           double lane_width,
                           int lanes_per_dir)
    : id_(id),
      center_(center),
      approach_length_(approach_length),
      box_half_(box_half),
      lane_width_(lane_width),
      lanes_per_dir_(lanes_per_dir),
      roads_{
          Road(Direction::North, center, approach_length, box_half, lane_width, lanes_per_dir),
          Road(Direction::South, center, approach_length, box_half, lane_width, lanes_per_dir),
          Road(Direction::East,  center, approach_length, box_half, lane_width, lanes_per_dir),
          Road(Direction::West,  center, approach_length, box_half, lane_width, lanes_per_dir)
      } {
    signal_.configure(24.0, 24.0, 3.0, 2.0);
}

BezierCurve Intersection::build_turn_curve(Direction in_dir, int in_lane, TurnIntent turn) const {
    int safe_in_lane = std::max(0, std::min(lanes_per_dir_ - 1, in_lane));
    Direction out_dir = turn_exit_dir(in_dir, turn);
    int out_lane = safe_in_lane;
    if (turn == TurnIntent::Left) out_lane = 0;
    else if (turn == TurnIntent::Right) out_lane = lanes_per_dir_ - 1;

    Vec2 p0 = road(in_dir).inbound_lane(safe_in_lane).end_point();
    Vec2 p2 = road(out_dir).outbound_lane(out_lane).start_point();
    Vec2 p1{(p0.x + p2.x) * 0.5, (p0.y + p2.y) * 0.5};

    if (turn != TurnIntent::Straight) {
        Vec2 f_in = dir_fwd(in_dir);
        if (std::abs(f_in.x) < 0.5) {
            // Inbound vertical (N/S), outbound horizontal (E/W)
            p1 = {p0.x, p2.y};
        } else {
            // Inbound horizontal (E/W), outbound vertical (N/S)
            p1 = {p2.x, p0.y};
        }
    }

    BezierCurve c{p0, p1, p2, 20.0};
    c.compute_length();
    return c;
}

void Intersection::reset_stats() {
    dir_counts_.fill(0);
    dir_queues_.fill(0);
    dir_waits_.fill(0.0);
    dir_densities_.fill(0.0);
    arrivals_.fill(0);
    departures_.fill(0);
}

void Intersection::update_stats(const std::vector<Vehicle>& vehicles) {
    dir_counts_.fill(0);
    dir_queues_.fill(0);
    std::array<double, 4> wait_sums{0.0, 0.0, 0.0, 0.0};

    for (const auto& v : vehicles) {
        if (v.intersection_id() != id_ || v.has_exited()) continue;
        if (v.has_cleared_intersection()) continue;
        int d = static_cast<int>(v.direction());
        dir_counts_[d]++;
        wait_sums[d] += v.waiting_time();
        if (v.state() == VehicleState::Queued || v.speed() < 0.8) {
            dir_queues_[d]++;
        }
    }

    for (int i = 0; i < 4; ++i) {
        dir_waits_[i] = dir_counts_[i] > 0 ? (wait_sums[i] / dir_counts_[i]) : 0.0;
        dir_densities_[i] = roads_[i].inbound_density(vehicles);
    }
}

int Intersection::total_vehicles() const {
    return std::accumulate(dir_counts_.begin(), dir_counts_.end(), 0);
}

int Intersection::total_queue() const {
    return std::accumulate(dir_queues_.begin(), dir_queues_.end(), 0);
}

double Intersection::avg_waiting_time() const {
    int n = total_vehicles();
    if (n == 0) return 0.0;
    double sum = 0.0;
    for (int i = 0; i < 4; ++i) sum += dir_waits_[i] * dir_counts_[i];
    return sum / n;
}

double Intersection::avg_density() const {
    return (dir_densities_[0] + dir_densities_[1] + dir_densities_[2] + dir_densities_[3]) / 4.0;
}

int Intersection::total_arrivals() const {
    return std::accumulate(arrivals_.begin(), arrivals_.end(), 0);
}

int Intersection::total_departures() const {
    return std::accumulate(departures_.begin(), departures_.end(), 0);
}

json::Value Intersection::to_json() const {
    json::Value obj = json::Value::object();
    obj["id"] = id_;
    obj["cx"] = center_.x;
    obj["cy"] = center_.y;
    obj["approach_length"] = approach_length_;
    obj["box_half"] = box_half_;
    obj["lane_width"] = lane_width_;
    obj["lanes_per_dir"] = lanes_per_dir_;
    obj["phase"] = to_string(signal_.phase());
    obj["signal"] = signal_.to_json();

    obj["vehicle_count"] = total_vehicles();
    obj["queue_length"] = total_queue();
    obj["avg_waiting_time"] = avg_waiting_time();
    obj["density"] = avg_density();
    obj["arrivals"] = total_arrivals();
    obj["departures"] = total_departures();

    json::Value dirs = json::Value::object();
    const char* names[4] = {"N", "S", "E", "W"};
    for (int i = 0; i < 4; ++i) {
        json::Value d = json::Value::object();
        d["count"] = dir_counts_[i];
        d["queue"] = dir_queues_[i];
        d["avg_wait"] = dir_waits_[i];
        d["density"] = dir_densities_[i];
        d["arrivals"] = arrivals_[i];
        d["departures"] = departures_[i];
        d["downstream"] = downstream_ids_[i];
        dirs[names[i]] = d;
    }
    obj["directions"] = dirs;
    return obj;
}

} // namespace traffic
