#include "Road.hpp"

#include <algorithm>

namespace traffic {

namespace {
Vec2 dir_forward(Direction d) {
    switch (d) {
        case Direction::North: return {0.0, -1.0};
        case Direction::South: return {0.0, 1.0};
        case Direction::East:  return {1.0, 0.0};
        case Direction::West:  return {-1.0, 0.0};
    }
    return {0.0, -1.0};
}

Vec2 dir_right(Direction d) {
    Vec2 f = dir_forward(d);
    return {-f.y, f.x};
}
} // namespace

Road::Road(Direction dir,
           Vec2 intersection_center,
           double approach_length,
           double box_half,
           double lane_width,
           int lanes_per_dir)
    : direction_(dir),
      speed_limit_(14.0),
      capacity_(lanes_per_dir * (approach_length / 7.0)) {
    Vec2 f = dir_forward(dir);
    Vec2 r = dir_right(dir);

    for (int i = 0; i < lanes_per_dir; ++i) {
        double lat = (i + 0.5) * lane_width;
        Vec2 in_start{
            intersection_center.x - (box_half + approach_length) * f.x + lat * r.x,
            intersection_center.y - (box_half + approach_length) * f.y + lat * r.y
        };
        Vec2 in_end{
            intersection_center.x - box_half * f.x + lat * r.x,
            intersection_center.y - box_half * f.y + lat * r.y
        };
        inbound_lanes_.emplace_back(dir, i, approach_length, in_start, in_end, true);

        Vec2 out_start{
            intersection_center.x + box_half * f.x + lat * r.x,
            intersection_center.y + box_half * f.y + lat * r.y
        };
        Vec2 out_end{
            intersection_center.x + (box_half + approach_length) * f.x + lat * r.x,
            intersection_center.y + (box_half + approach_length) * f.y + lat * r.y
        };
        outbound_lanes_.emplace_back(dir, i, approach_length, out_start, out_end, false);
    }
}

int Road::total_inbound_vehicles() const {
    int count = 0;
    for (const auto& lane : inbound_lanes_) {
        count += lane.vehicle_count();
    }
    return count;
}

double Road::inbound_density(const std::vector<Vehicle>& vehicles) const {
    if (inbound_lanes_.empty()) return 0.0;
    double sum = 0.0;
    for (const auto& lane : inbound_lanes_) {
        sum += lane.occupancy(vehicles);
    }
    return (sum / static_cast<double>(inbound_lanes_.size())) * 100.0;
}

} // namespace traffic
