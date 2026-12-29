#include "Vehicle.hpp"

#include <cmath>

namespace traffic {

Vehicle::Vehicle(int id,
                 VehicleType type,
                 Direction direction,
                 TurnIntent turn_intent,
                 int lane_index,
                 const std::string& intersection_id,
                 double spawn_time)
    : id_(id),
      type_(type),
      direction_(direction),
      turn_intent_(turn_intent),
      lane_index_(lane_index),
      intersection_id_(intersection_id),
      spawn_time_(spawn_time) {
    switch (type_) {
        case VehicleType::Car:
            length_ = 4.4;
            width_ = 1.9;
            max_speed_ = 14.0;
            max_accel_ = 2.6;
            comf_decel_ = 3.2;
            break;
        case VehicleType::Bus:
            length_ = 9.5;
            width_ = 2.45;
            max_speed_ = 11.0;
            max_accel_ = 1.6;
            comf_decel_ = 2.4;
            break;
        case VehicleType::Truck:
            length_ = 8.2;
            width_ = 2.4;
            max_speed_ = 11.5;
            max_accel_ = 1.7;
            comf_decel_ = 2.5;
            break;
        case VehicleType::Motorcycle:
            length_ = 2.3;
            width_ = 1.0;
            max_speed_ = 16.0;
            max_accel_ = 3.6;
            comf_decel_ = 4.0;
            break;
        case VehicleType::Emergency:
            length_ = 5.6;
            width_ = 2.1;
            max_speed_ = 18.0;
            max_accel_ = 3.4;
            comf_decel_ = 4.2;
            break;
    }
    speed_ = max_speed_ * 0.72;
}

Direction Vehicle::exit_direction() const {
    if (turn_intent_ == TurnIntent::Straight) return direction_;
    if (turn_intent_ == TurnIntent::Left) {
        switch (direction_) {
            case Direction::North: return Direction::West;
            case Direction::West:  return Direction::South;
            case Direction::South: return Direction::East;
            case Direction::East:  return Direction::North;
        }
    } else {
        switch (direction_) {
            case Direction::North: return Direction::East;
            case Direction::East:  return Direction::South;
            case Direction::South: return Direction::West;
            case Direction::West:  return Direction::North;
        }
    }
    return direction_;
}

void Vehicle::accumulate_time(double dt, bool is_waiting) {
    total_travel_time_ += dt;
    if (is_waiting) {
        waiting_time_ += dt;
        if (!was_stopped_) {
            stops_ += 1;
            was_stopped_ = true;
        }
    } else if (speed_ >= 1.2) {
        was_stopped_ = false;
    }
}

json::Value Vehicle::to_json() const {
    json::Value obj = json::Value::object();
    obj["id"] = id_;
    obj["type"] = to_string(type_);
    obj["direction"] = to_string(direction_);
    obj["exit_direction"] = to_string(exit_direction());
    obj["turn_intent"] = to_string(turn_intent_);
    obj["lane"] = lane_index_;
    obj["intersection_id"] = intersection_id_;
    obj["x"] = pos_.x;
    obj["y"] = pos_.y;
    obj["heading"] = heading_;
    obj["speed"] = speed_;
    obj["acceleration"] = acceleration_;
    obj["length"] = length_;
    obj["width"] = width_;
    obj["waiting_time"] = waiting_time_;
    obj["travel_time"] = total_travel_time_;
    obj["stops"] = stops_;
    obj["state"] = to_string(state_);
    obj["in_intersection"] = in_intersection_;
    return obj;
}

} // namespace traffic
