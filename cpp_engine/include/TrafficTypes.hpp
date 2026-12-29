#pragma once

#include <string>

namespace traffic {

enum class Direction {
    North = 0, // Moving northbound (from bottom toward top, entering from South approach)
    South = 1, // Moving southbound (from top toward bottom, entering from North approach)
    East  = 2, // Moving eastbound  (from left toward right, entering from West approach)
    West  = 3  // Moving westbound  (from right toward left, entering from East approach)
};

inline std::string to_string(Direction d) {
    switch (d) {
        case Direction::North: return "N";
        case Direction::South: return "S";
        case Direction::East:  return "E";
        case Direction::West:  return "W";
    }
    return "N";
}

inline Direction direction_from_string(const std::string& s) {
    if (s == "N" || s == "North" || s == "north") return Direction::North;
    if (s == "S" || s == "South" || s == "south") return Direction::South;
    if (s == "E" || s == "East"  || s == "east")  return Direction::East;
    if (s == "W" || s == "West"  || s == "west")  return Direction::West;
    return Direction::North;
}

enum class TurnIntent {
    Straight = 0,
    Left = 1,
    Right = 2
};

inline std::string to_string(TurnIntent t) {
    switch (t) {
        case TurnIntent::Straight: return "straight";
        case TurnIntent::Left:     return "left";
        case TurnIntent::Right:    return "right";
    }
    return "straight";
}

enum class VehicleType {
    Car = 0,
    Bus = 1,
    Truck = 2,
    Motorcycle = 3,
    Emergency = 4
};

inline std::string to_string(VehicleType t) {
    switch (t) {
        case VehicleType::Car:        return "car";
        case VehicleType::Bus:        return "bus";
        case VehicleType::Truck:      return "truck";
        case VehicleType::Motorcycle: return "motorcycle";
        case VehicleType::Emergency:  return "emergency";
    }
    return "car";
}

inline VehicleType vehicle_type_from_string(const std::string& s) {
    if (s == "bus") return VehicleType::Bus;
    if (s == "truck") return VehicleType::Truck;
    if (s == "motorcycle") return VehicleType::Motorcycle;
    if (s == "emergency") return VehicleType::Emergency;
    return VehicleType::Car;
}

enum class VehicleState {
    Moving = 0,
    Slowing = 1,
    Queued = 2,
    Crossing = 3,
    Exited = 4
};

inline std::string to_string(VehicleState s) {
    switch (s) {
        case VehicleState::Moving:   return "moving";
        case VehicleState::Slowing:  return "slowing";
        case VehicleState::Queued:   return "queued";
        case VehicleState::Crossing: return "crossing";
        case VehicleState::Exited:   return "exited";
    }
    return "moving";
}

enum class SignalColor {
    Red = 0,
    Yellow = 1,
    Green = 2
};

inline std::string to_string(SignalColor c) {
    switch (c) {
        case SignalColor::Red:    return "red";
        case SignalColor::Yellow: return "yellow";
        case SignalColor::Green:  return "green";
    }
    return "red";
}

enum class SignalPhase {
    NS_GREEN = 0,
    NS_YELLOW = 1,
    ALL_RED_TO_EW = 2,
    EW_GREEN = 3,
    EW_YELLOW = 4,
    ALL_RED_TO_NS = 5
};

inline std::string to_string(SignalPhase p) {
    switch (p) {
        case SignalPhase::NS_GREEN:      return "NS_GREEN";
        case SignalPhase::NS_YELLOW:     return "NS_YELLOW";
        case SignalPhase::ALL_RED_TO_EW: return "ALL_RED_TO_EW";
        case SignalPhase::EW_GREEN:      return "EW_GREEN";
        case SignalPhase::EW_YELLOW:     return "EW_YELLOW";
        case SignalPhase::ALL_RED_TO_NS: return "ALL_RED_TO_NS";
    }
    return "NS_GREEN";
}

enum class ScenarioType {
    Normal = 0,
    PeakHour = 1,
    Uneven = 2,
    Emergency = 3,
    TrafficSurge = 4,
    MultiIntersection = 5
};

inline std::string to_string(ScenarioType sc) {
    switch (sc) {
        case ScenarioType::Normal:            return "normal";
        case ScenarioType::PeakHour:          return "peak_hour";
        case ScenarioType::Uneven:            return "uneven";
        case ScenarioType::Emergency:         return "emergency";
        case ScenarioType::TrafficSurge:      return "traffic_surge";
        case ScenarioType::MultiIntersection: return "multi_intersection";
    }
    return "normal";
}

inline ScenarioType scenario_from_string(const std::string& s) {
    if (s == "peak_hour" || s == "peak") return ScenarioType::PeakHour;
    if (s == "uneven") return ScenarioType::Uneven;
    if (s == "emergency") return ScenarioType::Emergency;
    if (s == "traffic_surge" || s == "surge") return ScenarioType::TrafficSurge;
    if (s == "multi_intersection" || s == "multi") return ScenarioType::MultiIntersection;
    return ScenarioType::Normal;
}

struct Vec2 {
    double x = 0.0;
    double y = 0.0;
};

} // namespace traffic
