#include "TrafficSimulator.hpp"

#include <cassert>
#include <cmath>
#include <iostream>

void run_simulation_tests() {
    using namespace traffic;

    // 1. Test TrafficSignal phase transitions and safety (no simultaneous N/S and E/W greens)
    TrafficSignal sig;
    sig.configure(10.0, 10.0, 3.0, 2.0);
    assert(sig.color_for(Direction::North) == SignalColor::Green);
    assert(sig.color_for(Direction::East) == SignalColor::Red);

    for (int i = 0; i < 110; ++i) {
        sig.update(0.1);
        bool ns_open = (sig.color_for(Direction::North) != SignalColor::Red);
        bool ew_open = (sig.color_for(Direction::East) != SignalColor::Red);
        assert(!(ns_open && ew_open)); // Never conflicting green/yellow!
    }
    assert(sig.phase() == SignalPhase::NS_YELLOW || sig.phase() == SignalPhase::ALL_RED_TO_EW || sig.phase() == SignalPhase::EW_GREEN);

    // 2. Test vehicle movement, stopping at red signal, queue formation, and no overlap
    TrafficSimulator sim;
    SimulationConfig cfg;
    cfg.scenario = ScenarioType::Normal;
    cfg.seed = 101;
    cfg.ns_green = 12.0;
    cfg.ew_green = 12.0;
    sim.init(cfg, true);

    // Force Eastbound red (NS is green initially), spawn 3 Eastbound vehicles in lane 1
    assert(sim.spawn_manual_vehicle("INT-0", Direction::East, VehicleType::Car, TurnIntent::Straight, 1));
    sim.step(0.1, 15);
    assert(sim.spawn_manual_vehicle("INT-0", Direction::East, VehicleType::Bus, TurnIntent::Straight, 1));
    sim.step(0.1, 25);
    assert(sim.spawn_manual_vehicle("INT-0", Direction::East, VehicleType::Truck, TurnIntent::Right, 1));

    // Step 6 seconds while EW is Red -> Eastbound vehicles must stop before stop line (progress <= lane.length = 90)
    sim.step(0.1, 60);
    for (const auto& v : sim.vehicles()) {
        if (v.direction() == Direction::East && !v.has_cleared_intersection() && !v.is_in_intersection()) {
            assert(v.progress() <= 90.05);
        }
        // Check no overlapping vehicles on same intersection/direction/lane/segment
        for (const auto& u : sim.vehicles()) {
            if (u.id() == v.id()) continue;
            if (u.intersection_id() == v.intersection_id() &&
                u.direction() == v.direction() &&
                u.lane_index() == v.lane_index() &&
                u.has_cleared_intersection() == v.has_cleared_intersection() &&
                !u.is_in_intersection() && !v.is_in_intersection()) {
                double dist = std::abs(u.progress() - v.progress());
                double min_req = (u.progress() > v.progress()) ? u.length() : v.length();
                assert(dist >= min_req + 0.5);
            }
        }
    }

    // Step another 25 seconds -> EW gets green, queues clear, throughput > 0
    sim.step(0.1, 250);
    assert(sim.metrics().throughput() > 0);
    assert(sim.metrics().total_vehicles() >= 0);

    // 3. Test Emergency vehicle safe priority preemption (never produces conflicting greens)
    TrafficSimulator emer_sim;
    SimulationConfig ecfg;
    ecfg.scenario = ScenarioType::Emergency;
    ecfg.seed = 77;
    emer_sim.init(ecfg, true);
    emer_sim.spawn_manual_vehicle("INT-0", Direction::East, VehicleType::Emergency, TurnIntent::Straight, 0);
    for (int step_i = 0; step_i < 150; ++step_i) {
        emer_sim.step(0.1, 1);
        const auto& s = emer_sim.network().intersections()[0].signal();
        bool ns_g = (s.color_for(Direction::North) != SignalColor::Red);
        bool ew_g = (s.color_for(Direction::East) != SignalColor::Red);
        assert(!(ns_g && ew_g));
    }

    // 4. Test deterministic reproducibility with identical seed
    TrafficSimulator a, b;
    SimulationConfig rcfg;
    rcfg.scenario = ScenarioType::PeakHour;
    rcfg.seed = 2026;
    a.init(rcfg, true);
    b.init(rcfg, true);
    a.step(0.1, 200);
    b.step(0.1, 200);
    assert(a.metrics().throughput() == b.metrics().throughput());
    assert(std::abs(a.metrics().avg_waiting_time() - b.metrics().avg_waiting_time()) < 1e-9);
    assert(a.vehicles().size() == b.vehicles().size());

    // 5. Test Multi-Intersection propagation across connected 2x2 intersections without teleporting
    TrafficSimulator multi;
    SimulationConfig mcfg;
    mcfg.scenario = ScenarioType::MultiIntersection;
    mcfg.seed = 314;
    multi.init(mcfg, true);
    assert(multi.network().count_intersections() == 4);
    multi.step(0.1, 350); // 35s allows vehicles to cross INT-0, drive along link, and enter INT-1/INT-2
    const auto* inter1 = multi.network().find_intersection("INT-1");
    assert(inter1 != nullptr);
    assert(inter1->total_arrivals() > 0);
    assert(multi.metrics().throughput() > 0);

    std::cout << "Phase 2 C++ simulation tests passed!" << std::endl;
}
