#pragma once

#include "Lane.hpp"
#include "TrafficTypes.hpp"

#include <vector>

namespace traffic {

class Road {
public:
    Road() = default;
    Road(Direction dir, Vec2 intersection_center, double approach_length, double box_half, double lane_width, int lanes_per_dir = 2);

    Direction direction() const { return direction_; }
    int lanes_per_dir() const { return static_cast<int>(inbound_lanes_.size()); }
    double speed_limit() const { return speed_limit_; }
    double capacity() const { return capacity_; }

    Lane& inbound_lane(int idx) { return inbound_lanes_.at(idx); }
    const Lane& inbound_lane(int idx) const { return inbound_lanes_.at(idx); }
    Lane& outbound_lane(int idx) { return outbound_lanes_.at(idx); }
    const Lane& outbound_lane(int idx) const { return outbound_lanes_.at(idx); }

    std::vector<Lane>& inbound_lanes() { return inbound_lanes_; }
    const std::vector<Lane>& inbound_lanes() const { return inbound_lanes_; }
    std::vector<Lane>& outbound_lanes() { return outbound_lanes_; }
    const std::vector<Lane>& outbound_lanes() const { return outbound_lanes_; }

    int total_inbound_vehicles() const;
    double inbound_density(const std::vector<Vehicle>& vehicles) const;

private:
    Direction direction_ = Direction::North;
    double speed_limit_ = 14.0;
    double capacity_ = 28.0;
    std::vector<Lane> inbound_lanes_;
    std::vector<Lane> outbound_lanes_;
};

} // namespace traffic
