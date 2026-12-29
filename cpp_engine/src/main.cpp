#include "TrafficSimulator.hpp"
#include "json_lite.hpp"

#include <iostream>
#include <string>

using traffic::json::Value;

namespace {

traffic::SimulationConfig parse_config(const Value& req, const traffic::SimulationConfig& prev) {
    traffic::SimulationConfig cfg = prev;
    if (req.contains("scenario") && req.get("scenario").is_string()) {
        cfg.scenario = traffic::scenario_from_string(req.get("scenario").as_string());
    }
    if (req.contains("seed") && req.get("seed").is_number()) {
        cfg.seed = static_cast<unsigned int>(std::max(1, req.get("seed").as_int()));
    }
    if (req.contains("density_scale") && req.get("density_scale").is_number()) {
        cfg.density_scale = req.get("density_scale").as_double(1.0);
    }
    if (req.contains("adaptive_mode") && req.get("adaptive_mode").is_bool()) {
        cfg.adaptive_mode = req.get("adaptive_mode").as_bool(false);
    }
    if (req.contains("ns_green") && req.get("ns_green").is_number()) {
        cfg.ns_green = req.get("ns_green").as_double(24.0);
    }
    if (req.contains("ew_green") && req.get("ew_green").is_number()) {
        cfg.ew_green = req.get("ew_green").as_double(24.0);
    }
    if (req.contains("yellow_duration") && req.get("yellow_duration").is_number()) {
        cfg.yellow_duration = req.get("yellow_duration").as_double(3.0);
    }
    if (req.contains("all_red_duration") && req.get("all_red_duration").is_number()) {
        cfg.all_red_duration = req.get("all_red_duration").as_double(2.0);
    }
    return cfg;
}

Value handle_command(const Value& req, traffic::TrafficSimulator& sim, bool& should_exit) {
    const std::string cmd = req.get("cmd").as_string();
    if (cmd == "ping") {
        Value resp = Value::object();
        resp["ok"] = true;
        resp["pong"] = true;
        resp["engine"] = "traffic_sim_cpp17";
        return resp;
    }
    if (cmd == "init") {
        auto cfg = parse_config(req, traffic::SimulationConfig{});
        bool running = req.get("running").as_bool(false);
        sim.init(cfg, running);
        return sim.state_json();
    }
    if (cmd == "pause") {
        sim.set_running(false);
        return sim.state_json();
    }
    if (cmd == "resume") {
        sim.set_running(true);
        return sim.state_json();
    }
    if (cmd == "reset") {
        sim.reset();
        return sim.state_json();
    }
    if (cmd == "step") {
        double dt = req.get("dt").as_double(0.1);
        int steps = req.get("steps").as_int(1);
        sim.step(dt, steps);
        return sim.state_json();
    }
    if (cmd == "set_scenario") {
        auto sc = traffic::scenario_from_string(req.get("scenario").as_string_or("normal"));
        double density = req.contains("density_scale") ? req.get("density_scale").as_double(sim.config().density_scale) : sim.config().density_scale;
        unsigned int seed = req.contains("seed") ? static_cast<unsigned int>(std::max(1, req.get("seed").as_int())) : sim.config().seed;
        sim.set_scenario(sc, density, seed);
        return sim.state_json();
    }
    if (cmd == "set_density") {
        sim.set_density_scale(req.get("density_scale").as_double(1.0));
        return sim.state_json();
    }
    if (cmd == "set_adaptive") {
        sim.set_adaptive_mode(req.get("adaptive_mode").as_bool(false));
        return sim.state_json();
    }
    if (cmd == "set_signal_timings") {
        std::string inter_id = req.get("intersection_id").as_string_or("INT-0");
        double ns_green = req.get("ns_green").as_double(24.0);
        double ew_green = req.get("ew_green").as_double(24.0);
        sim.apply_signal_timings(inter_id, ns_green, ew_green);
        return sim.state_json();
    }
    if (cmd == "set_manual_signal") {
        std::string inter_id = req.get("intersection_id").as_string_or("INT-0");
        bool manual = (req.get("mode").as_string_or("manual") == "manual");
        std::string ph_str = req.get("phase").as_string_or("NS_GREEN");
        traffic::SignalPhase ph = (ph_str == "EW_GREEN") ? traffic::SignalPhase::EW_GREEN : traffic::SignalPhase::NS_GREEN;
        if (req.contains("ns_green") && req.contains("ew_green")) {
            sim.apply_signal_timings(inter_id, req.get("ns_green").as_double(24.0), req.get("ew_green").as_double(24.0));
        }
        sim.set_manual_signal(inter_id, manual, ph);
        return sim.state_json();
    }
    if (cmd == "spawn_vehicle") {
        std::string inter_id = req.get("intersection_id").as_string_or("INT-0");
        auto dir = traffic::direction_from_string(req.get("direction").as_string_or("N"));
        auto vtype = traffic::vehicle_type_from_string(req.get("vehicle_type").as_string_or("car"));
        std::string t_str = req.get("turn_intent").as_string_or("straight");
        traffic::TurnIntent turn = traffic::TurnIntent::Straight;
        if (t_str == "left") turn = traffic::TurnIntent::Left;
        else if (t_str == "right") turn = traffic::TurnIntent::Right;
        int lane = req.contains("lane_index") && req.get("lane_index").is_number() ? req.get("lane_index").as_int(-1) : -1;
        bool spawned = sim.spawn_manual_vehicle(inter_id, dir, vtype, turn, lane);
        Value resp = sim.state_json();
        resp["spawned"] = spawned;
        return resp;
    }
    if (cmd == "get_state" || cmd == "get_metrics") {
        return sim.state_json();
    }
    if (cmd == "shutdown") {
        should_exit = true;
        Value resp = Value::object();
        resp["ok"] = true;
        resp["shutdown"] = true;
        return resp;
    }

    Value err = Value::object();
    err["ok"] = false;
    err["error"] = "Unknown command: " + cmd;
    return err;
}

} // namespace

int main(int argc, char** argv) {
    bool interactive = false;
    for (int i = 1; i < argc; ++i) {
        if (std::string(argv[i]) == "--interactive") {
            interactive = true;
        }
    }

    traffic::TrafficSimulator sim;
    if (!interactive) {
        Value resp = Value::object();
        resp["ok"] = true;
        resp["mode"] = "oneshot";
        resp["engine"] = "traffic_sim_cpp17";
        std::cout << resp.dump() << std::endl;
        return 0;
    }

    std::string line;
    bool should_exit = false;
    while (!should_exit && std::getline(std::cin, line)) {
        if (line.empty()) continue;
        try {
            Value req = Value::parse(line);
            Value resp = handle_command(req, sim, should_exit);
            std::cout << resp.dump() << std::endl;
        } catch (const std::exception& ex) {
            Value err = Value::object();
            err["ok"] = false;
            err["error"] = std::string("Invalid request: ") + ex.what();
            std::cout << err.dump() << std::endl;
        }
    }
    return 0;
}
