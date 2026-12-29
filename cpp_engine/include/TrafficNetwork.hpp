#pragma once

#include "Intersection.hpp"
#include "json_lite.hpp"

#include <string>
#include <vector>

namespace traffic {

class TrafficNetwork {
public:
    TrafficNetwork() = default;

    void build_single_intersection();
    void build_multi_intersection_grid(int rows = 1, int cols = 2, double spacing = 120.0);

    std::vector<Intersection>& intersections() { return intersections_; }
    const std::vector<Intersection>& intersections() const { return intersections_; }

    Intersection* find_intersection(const std::string& id);
    const Intersection* find_intersection(const std::string& id) const;

    bool is_entry_boundary(const std::string& intersection_id, Direction travel_dir) const;
    int count_intersections() const { return static_cast<int>(intersections_.size()); }

    json::Value geometry_json() const;

private:
    std::vector<Intersection> intersections_;
};

} // namespace traffic
