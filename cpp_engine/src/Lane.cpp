#include "Lane.hpp"

#include <algorithm>
#include <cmath>

namespace traffic {

Lane::Lane(Direction dir, int index, double length, Vec2 start_pt, Vec2 end_pt, bool is_inbound)
    : direction_(dir),
      index_(index),
      length_(length),
      start_pt_(start_pt),
      end_pt_(end_pt),
      is_inbound_(is_inbound) {
    double dx = end_pt_.x - start_pt_.x;
    double dy = end_pt_.y - start_pt_.y;
    double norm = std::hypot(dx, dy);
    if (norm > 1e-9) {
        unit_dir_ = {dx / norm, dy / norm};
        heading_ = std::atan2(dy, dx);
    }
}

Vec2 Lane::point_at(double progress) const {
    double clamped = std::max(0.0, std::min(length_, progress));
    return {
        start_pt_.x + unit_dir_.x * clamped,
        start_pt_.y + unit_dir_.y * clamped
    };
}

double Lane::occupancy(const std::vector<Vehicle>& all_vehicles) const {
    if (length_ <= 1e-6) return 0.0;
    double occupied = 0.0;
    for (int vid : vehicle_ids_) {
        for (const auto& v : all_vehicles) {
            if (v.id() == vid) {
                occupied += (v.length() + 1.5);
                break;
            }
        }
    }
    return std::min(1.0, occupied / length_);
}

} // namespace traffic
