#include "json_lite.hpp"
#include "TrafficTypes.hpp"

#include <cassert>
#include <cmath>
#include <iostream>

using traffic::json::Value;

void run_simulation_tests();

int main() {
    // 1. Test JSON parsing and serialization roundtrip
    const std::string raw = R"({"cmd":"init","scenario":"peak_hour","dt":0.1,"steps":5,"flags":[true,false,null],"nested":{"x":42}})";
    Value parsed = Value::parse(raw);
    assert(parsed.is_object());
    assert(parsed.get("cmd").as_string() == "init");
    assert(parsed.get("scenario").as_string() == "peak_hour");
    assert(std::abs(parsed.get("dt").as_double() - 0.1) < 1e-9);
    assert(parsed.get("steps").as_int() == 5);
    assert(parsed.get("flags").as_array().size() == 3);
    assert(parsed.get("flags").as_array()[0].as_bool() == true);
    assert(parsed.get("flags").as_array()[1].as_bool() == false);
    assert(parsed.get("flags").as_array()[2].is_null());
    assert(parsed.get("nested").get("x").as_int() == 42);

    std::string dumped = parsed.dump();
    Value reparsed = Value::parse(dumped);
    assert(reparsed.get("cmd").as_string() == "init");
    assert(reparsed.get("nested").get("x").as_int() == 42);

    // 2. Test escaping
    Value msg = Value::object();
    msg["text"] = "line1\n\"quoted\"\\slash";
    Value msg2 = Value::parse(msg.dump());
    assert(msg2.get("text").as_string() == "line1\n\"quoted\"\\slash");

    // 3. Test enum string conversions
    assert(traffic::to_string(traffic::Direction::North) == "N");
    assert(traffic::direction_from_string("W") == traffic::Direction::West);
    assert(traffic::to_string(traffic::VehicleType::Emergency) == "emergency");
    assert(traffic::scenario_from_string("traffic_surge") == traffic::ScenarioType::TrafficSurge);

    std::cout << "Phase 1 C++ unit tests passed!" << std::endl;
    run_simulation_tests();
    return 0;
}
