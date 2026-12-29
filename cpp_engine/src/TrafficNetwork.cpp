#include "TrafficNetwork.hpp"

namespace traffic {

void TrafficNetwork::build_single_intersection() {
    intersections_.clear();
    intersections_.emplace_back("INT-0", Vec2{0.0, 0.0}, 90.0, 10.0, 3.6, 2);
}

void TrafficNetwork::build_multi_intersection_grid(int rows, int cols, double spacing) {
    intersections_.clear();
    double box_half = 10.0;
    double approach_len = std::max(30.0, (spacing - 2.0 * box_half) * 0.5);
    double x0 = -0.5 * (cols - 1) * spacing;
    double y0 = -0.5 * (rows - 1) * spacing;

    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            std::string id = "INT-" + std::to_string(r * cols + c);
            Vec2 center{x0 + c * spacing, y0 + r * spacing};
            intersections_.emplace_back(id, center, approach_len, box_half, 3.6, 2);
        }
    }

    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            Intersection& cur = intersections_[r * cols + c];
            if (c + 1 < cols) cur.set_downstream(Direction::East, intersections_[r * cols + (c + 1)].id());
            if (c - 1 >= 0)   cur.set_downstream(Direction::West, intersections_[r * cols + (c - 1)].id());
            if (r + 1 < rows) cur.set_downstream(Direction::South, intersections_[(r + 1) * cols + c].id());
            if (r - 1 >= 0)   cur.set_downstream(Direction::North, intersections_[(r - 1) * cols + c].id());
        }
    }
}

Intersection* TrafficNetwork::find_intersection(const std::string& id) {
    for (auto& inter : intersections_) {
        if (inter.id() == id) return &inter;
    }
    return nullptr;
}

const Intersection* TrafficNetwork::find_intersection(const std::string& id) const {
    for (const auto& inter : intersections_) {
        if (inter.id() == id) return &inter;
    }
    return nullptr;
}

bool TrafficNetwork::is_entry_boundary(const std::string& intersection_id, Direction travel_dir) const {
    // Travel direction `travel_dir` enters `intersection_id` from the opposite side.
    // It is an external boundary entry iff no upstream intersection feeds into it along `travel_dir`.
    for (const auto& other : intersections_) {
        if (other.id() != intersection_id && other.downstream(travel_dir) == intersection_id) {
            return false;
        }
    }
    return true;
}

json::Value TrafficNetwork::geometry_json() const {
    json::Value arr = json::Value::array();
    for (const auto& inter : intersections_) {
        json::Value g = json::Value::object();
        g["id"] = inter.id();
        g["cx"] = inter.center().x;
        g["cy"] = inter.center().y;
        g["approach_length"] = inter.approach_length();
        g["box_half"] = inter.box_half();
        g["lane_width"] = inter.lane_width();
        g["lanes_per_dir"] = inter.lanes_per_dir();
        arr.push_back(g);
    }
    return arr;
}

} // namespace traffic
