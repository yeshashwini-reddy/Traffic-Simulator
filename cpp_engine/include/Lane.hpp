#pragma once

#include "TrafficTypes.hpp"
#include "Vehicle.hpp"

#include <vector>

namespace traffic {

class Lane {
public:
    Lane() = default;
    Lane(Direction dir, int index, double length, Vec2 start_pt, Vec2 end_pt, bool is_inbound);

    Direction direction() const { return direction_; }
    int index() const { return index_; }
    double length() const { return length_; }
    Vec2 start_point() const { return start_pt_; }
    Vec2 end_point() const { return end_pt_; }
    Vec2 unit_dir() const { return unit_dir_; }
    double heading() const { return heading_; }
    bool is_inbound() const { return is_inbound_; }

    Vec2 point_at(double progress) const;
    int vehicle_count() const { return static_cast<int>(vehicle_ids_.size()); }
    double occupancy(const std::vector<Vehicle>& all_vehicles) const;

    void clear_vehicles() { vehicle_ids_.clear(); }
    void add_vehicle_id(int vid) { vehicle_ids_.push_back(vid); }
    const std::vector<int>& vehicle_ids() const { return vehicle_ids_; }

private:
    Direction direction_ = Direction::North;
    int index_ = 0;
    double length_ = 90.0;
    Vec2 start_pt_{0.0, 0.0};
    Vec2 end_pt_{0.0, 0.0};
    Vec2 unit_dir_{0.0, -1.0};
    double heading_ = 0.0;
    bool is_inbound_ = true;
    std::vector<int> vehicle_ids_;
};

} // namespace traffic
