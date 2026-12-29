#pragma once

#include "TrafficTypes.hpp"
#include "json_lite.hpp"

#include <string>

namespace traffic {

class Vehicle {
public:
    Vehicle() = default;
    Vehicle(int id,
            VehicleType type,
            Direction direction,
            TurnIntent turn_intent,
            int lane_index,
            const std::string& intersection_id,
            double spawn_time);

    int id() const { return id_; }
    VehicleType type() const { return type_; }
    Direction direction() const { return direction_; }
    Direction exit_direction() const;
    TurnIntent turn_intent() const { return turn_intent_; }
    int lane_index() const { return lane_index_; }
    const std::string& intersection_id() const { return intersection_id_; }
    void set_intersection_id(const std::string& id) { intersection_id_ = id; }
    void set_lane_index(int idx) { lane_index_ = idx; }
    void set_direction(Direction d) { direction_ = d; }
    void set_turn_intent(TurnIntent t) { turn_intent_ = t; }

    Vec2 position() const { return pos_; }
    void set_position(Vec2 p) { pos_ = p; }
    double heading() const { return heading_; }
    void set_heading(double h) { heading_ = h; }

    double speed() const { return speed_; }
    void set_speed(double v) { speed_ = v; }
    double max_speed() const { return max_speed_; }
    double max_accel() const { return max_accel_; }
    double comf_decel() const { return comf_decel_; }
    double acceleration() const { return acceleration_; }
    void set_acceleration(double a) { acceleration_ = a; }

    double length() const { return length_; }
    double width() const { return width_; }

    double progress() const { return progress_; }
    void set_progress(double p) { progress_ = p; }

    double waiting_time() const { return waiting_time_; }
    double total_travel_time() const { return total_travel_time_; }
    int stops() const { return stops_; }
    VehicleState state() const { return state_; }
    void set_state(VehicleState s) { state_ = s; }

    bool is_in_intersection() const { return in_intersection_; }
    void set_in_intersection(bool v) { in_intersection_ = v; }
    bool has_exited() const { return state_ == VehicleState::Exited; }
    bool has_cleared_intersection() const { return cleared_intersection_; }
    void set_cleared_intersection(bool v) { cleared_intersection_ = v; }

    double bezier_u() const { return bezier_u_; }
    void set_bezier_u(double u) { bezier_u_ = u; }

    void accumulate_time(double dt, bool is_waiting);
    json::Value to_json() const;

private:
    int id_ = 0;
    VehicleType type_ = VehicleType::Car;
    Direction direction_ = Direction::North;
    TurnIntent turn_intent_ = TurnIntent::Straight;
    int lane_index_ = 0;
    std::string intersection_id_ = "INT-0";

    Vec2 pos_{0.0, 0.0};
    double heading_ = 0.0;
    double speed_ = 0.0;
    double max_speed_ = 14.0;
    double max_accel_ = 2.6;
    double comf_decel_ = 3.2;
    double acceleration_ = 0.0;
    double length_ = 4.4;
    double width_ = 1.9;

    double progress_ = 0.0; // Distance along current segment (inbound lane or exit lane)
    double bezier_u_ = 0.0; // Parameter [0,1] while traversing intersection curve
    bool in_intersection_ = false;
    bool cleared_intersection_ = false;

    double spawn_time_ = 0.0;
    double waiting_time_ = 0.0;
    double total_travel_time_ = 0.0;
    int stops_ = 0;
    bool was_stopped_ = false;
    VehicleState state_ = VehicleState::Moving;
};

} // namespace traffic
