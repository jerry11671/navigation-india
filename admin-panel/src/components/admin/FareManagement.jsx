import React, { useCallback, useEffect, useMemo, useState } from "react";
import axios from "axios";

import AdminSidebar from "./AdminSidebar";
import { useAuth } from "../../AuthContext";

const TABS = {
  PRICING: "PRICING",
  SUBSCRIPTIONS: "SUBSCRIPTIONS",
  SIMULATOR: "SIMULATOR",
};

const emptyFareDraft = {
  city_id: "GLOBAL",
  vehicle_type: "",
  category: "PASSENGER",
  pricing_model: "DISTANCE_TIME",
  base_fare: "0",
  per_km_rate: "0",
  per_minute_rate: "0",
  gst_percent: "5",
  min_shift_hours: "",
  commission_type: "PERCENT",
  commission_value: "0",
  commission_cap: "",
  bid_step_amount: "0",
  min_bid_floor_percent: "0",
  is_active: true,
};

const emptyPlanDraft = {
  name: "",
  price: "0",
  validity_days: "30",
  payout_speed: "DAILY_MIDNIGHT",
  cancellation_waiver_count: "0",
  penalty_discount_percent: "0",
  support_tier: "BOT",
  daily_trip_time_limit_minutes: "0",
  commission_discount_percent: "0",
};

const FareManagement = () => {
  const { treasurerpath } = useAuth();

  const [activeTab, setActiveTab] = useState(TABS.PRICING);

  const [loadingFares, setLoadingFares] = useState(false);
  const [faresError, setFaresError] = useState("");
  const [fareRules, setFareRules] = useState([]);
  const [fareSearch, setFareSearch] = useState("");

  const [showFareModal, setShowFareModal] = useState(false);
  const [fareModalError, setFareModalError] = useState("");
  const [fareSaving, setFareSaving] = useState(false);
  const [selectedFare, setSelectedFare] = useState(null);
  const [fareDraft, setFareDraft] = useState(emptyFareDraft);

  const [loadingPlans, setLoadingPlans] = useState(false);
  const [plansError, setPlansError] = useState("");
  const [plans, setPlans] = useState([]);

  const [showPlanModal, setShowPlanModal] = useState(false);
  const [planSaving, setPlanSaving] = useState(false);
  const [planModalError, setPlanModalError] = useState("");
  const [planDraft, setPlanDraft] = useState(emptyPlanDraft);

  const [simVehicleType, setSimVehicleType] = useState("auto");
  const [simCityId, setSimCityId] = useState("GLOBAL");
  const [simDistKm, setSimDistKm] = useState("5");
  const [simTimeMin, setSimTimeMin] = useState("0");
  const [simConfirmedTime, setSimConfirmedTime] = useState(false);
  const [simDisplay, setSimDisplay] = useState(null);
  const [simBreakdown, setSimBreakdown] = useState(null);
  const [simError, setSimError] = useState("");
  const [simLoading, setSimLoading] = useState(false);

  const token = sessionStorage.getItem("token");

  const filteredFares = useMemo(() => {
    const q = fareSearch.trim().toLowerCase();
    if (!q) return fareRules;
    return fareRules.filter((r) => {
      return (
        String(r.vehicle_type || "").toLowerCase().includes(q) ||
        String(r.category || "").toLowerCase().includes(q) ||
        String(r.pricing_model || "").toLowerCase().includes(q) ||
        String(r.city_id || "").toLowerCase().includes(q)
      );
    });
  }, [fareRules, fareSearch]);

  const fetchFares = useCallback(async () => {
    try {
      setLoadingFares(true);
      setFaresError("");
      const response = await axios.get(`${treasurerpath}/fares`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setFareRules(Array.isArray(response.data) ? response.data : []);
    } catch (e) {
      setFaresError(e?.response?.data?.detail || e?.message || "Failed to load fares");
    } finally {
      setLoadingFares(false);
    }
  }, [token, treasurerpath]);

  const fetchPlans = useCallback(async () => {
    try {
      setLoadingPlans(true);
      setPlansError("");
      const response = await axios.get(`${treasurerpath}/subscriptions/plans`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setPlans(Array.isArray(response.data) ? response.data : []);
    } catch (e) {
      setPlansError(e?.response?.data?.detail || e?.message || "Failed to load subscription plans");
    } finally {
      setLoadingPlans(false);
    }
  }, [token, treasurerpath]);

  useEffect(() => {
    fetchFares();
    fetchPlans();
  }, [fetchFares, fetchPlans]);

  const openFareModal = (fare) => {
    setFareModalError("");
    setSelectedFare(fare || null);
    if (!fare) {
      setFareDraft(emptyFareDraft);
    } else {
      setFareDraft({
        city_id: fare.city_id || "GLOBAL",
        vehicle_type: fare.vehicle_type || "",
        category: fare.category || "PASSENGER",
        pricing_model: fare.pricing_model || "DISTANCE_TIME",
        base_fare: String(fare.base_fare ?? "0"),
        per_km_rate: String(fare.per_km_rate ?? "0"),
        per_minute_rate: String(fare.per_minute_rate ?? "0"),
        gst_percent: String(fare.gst_percent ?? "5"),
        min_shift_hours: fare.min_shift_hours === null || fare.min_shift_hours === undefined ? "" : String(fare.min_shift_hours),
        commission_type: fare.commission_type || "PERCENT",
        commission_value: String(fare.commission_value ?? "0"),
        commission_cap: fare.commission_cap === null || fare.commission_cap === undefined ? "" : String(fare.commission_cap),
        bid_step_amount: String(fare.bid_step_amount ?? "0"),
        min_bid_floor_percent: String(fare.min_bid_floor_percent ?? "0"),
        is_active: Boolean(fare.is_active),
      });
    }
    setShowFareModal(true);
  };

  const saveFare = async () => {
    try {
      setFareSaving(true);
      setFareModalError("");

      if (!fareDraft.vehicle_type.trim()) {
        setFareModalError("vehicle_type is required");
        return;
      }

      const payload = {
        city_id: fareDraft.city_id || "GLOBAL",
        vehicle_type: fareDraft.vehicle_type.trim(),
        category: fareDraft.category,
        pricing_model: fareDraft.pricing_model,
        base_fare: parseFloat(fareDraft.base_fare || "0"),
        per_km_rate: parseFloat(fareDraft.per_km_rate || "0"),
        per_minute_rate: parseFloat(fareDraft.per_minute_rate || "0"),
        gst_percent: parseFloat(fareDraft.gst_percent || "0"),
        min_shift_hours: fareDraft.min_shift_hours === "" ? null : parseFloat(fareDraft.min_shift_hours),
        commission_type: fareDraft.commission_type,
        commission_value: parseFloat(fareDraft.commission_value || "0"),
        commission_cap: fareDraft.commission_cap === "" ? null : parseFloat(fareDraft.commission_cap),
        bid_step_amount: parseFloat(fareDraft.bid_step_amount || "0"),
        min_bid_floor_percent: parseFloat(fareDraft.min_bid_floor_percent || "0"),
        is_active: Boolean(fareDraft.is_active),
        expected_version: selectedFare ? selectedFare.version : null,
      };

      const response = await axios.post(`${treasurerpath}/fares`, payload, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
      });

      setShowFareModal(false);
      setSelectedFare(null);
      setFareDraft(emptyFareDraft);

      const saved = response.data;
      setFareRules((prev) => {
        const idx = prev.findIndex(
          (r) => r.city_id === saved.city_id && r.vehicle_type === saved.vehicle_type
        );
        if (idx === -1) return [saved, ...prev];
        const next = [...prev];
        next[idx] = saved;
        return next;
      });
    } catch (e) {
      setFareModalError(e?.response?.data?.detail || e?.message || "Failed to save fare rule");
    } finally {
      setFareSaving(false);
    }
  };

  const openPlanModal = (plan) => {
    setPlanModalError("");
    if (!plan) {
      setPlanDraft(emptyPlanDraft);
    } else {
      setPlanDraft({
        name: plan.name || "",
        price: String(plan.price ?? "0"),
        validity_days: String(plan.validity_days ?? "30"),
        payout_speed: plan.payout_speed || "DAILY_MIDNIGHT",
        cancellation_waiver_count: String(plan.cancellation_waiver_count ?? "0"),
        penalty_discount_percent: String(plan.penalty_discount_percent ?? "0"),
        support_tier: plan.support_tier || "BOT",
        daily_trip_time_limit_minutes: String(plan.daily_trip_time_limit_minutes ?? "0"),
        commission_discount_percent: String(plan.commission_discount_percent ?? "0"),
      });
    }
    setShowPlanModal(true);
  };

  const savePlan = async () => {
    try {
      setPlanSaving(true);
      setPlanModalError("");

      if (!planDraft.name.trim()) {
        setPlanModalError("name is required");
        return;
      }

      const payload = {
        name: planDraft.name.trim(),
        price: parseFloat(planDraft.price || "0"),
        validity_days: parseInt(planDraft.validity_days || "0", 10),
        payout_speed: planDraft.payout_speed,
        cancellation_waiver_count: parseInt(planDraft.cancellation_waiver_count || "0", 10),
        penalty_discount_percent: parseFloat(planDraft.penalty_discount_percent || "0"),
        support_tier: planDraft.support_tier,
        daily_trip_time_limit_minutes: parseInt(planDraft.daily_trip_time_limit_minutes || "0", 10),
        commission_discount_percent: parseFloat(planDraft.commission_discount_percent || "0"),
      };

      const response = await axios.post(`${treasurerpath}/subscriptions/plans`, payload, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
      });

      const saved = response.data;
      setPlans((prev) => {
        const idx = prev.findIndex((p) => p.name === saved.name);
        if (idx === -1) return [saved, ...prev];
        const next = [...prev];
        next[idx] = saved;
        return next;
      });

      setShowPlanModal(false);
      setPlanDraft(emptyPlanDraft);
    } catch (e) {
      setPlanModalError(e?.response?.data?.detail || e?.message || "Failed to save plan");
    } finally {
      setPlanSaving(false);
    }
  };

  const runSimulator = async () => {
    try {
      setSimLoading(true);
      setSimError("");
      setSimDisplay(null);
      setSimBreakdown(null);

      const displayPayload = {
        city_id: simCityId || "GLOBAL",
        vehicle_type: simVehicleType,
        dist_km: parseFloat(simDistKm || "0"),
        time_min: parseFloat(simTimeMin || "0"),
      };

      const displayResp = await axios.post(`${treasurerpath}/fares/display`, displayPayload, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
      });

      const simulatePayload = {
        city_id: simCityId || "GLOBAL",
        vehicle_type: simVehicleType,
        dist_km: parseFloat(simDistKm || "0"),
        time_min: parseFloat(simTimeMin || "0"),
        confirmed_time: Boolean(simConfirmedTime),
        subscription: plans.find((p) => p.name === "Gold") || null,
      };

      const simulateResp = await axios.post(`${treasurerpath}/fares/simulate`, simulatePayload, {
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
      });

      setSimDisplay(displayResp.data);
      setSimBreakdown(simulateResp.data);
    } catch (e) {
      setSimError(e?.response?.data?.detail || e?.message || "Simulation failed");
    } finally {
      setSimLoading(false);
    }
  };

  const renderTabs = () => {
    return (
      <div className="d-flex gap-2 mb-3">
        <button
          className={`btn ${activeTab === TABS.PRICING ? "btn-primary" : "btn-outline-primary"}`}
          onClick={() => setActiveTab(TABS.PRICING)}
        >
          Vehicle Pricing
        </button>
        <button
          className={`btn ${activeTab === TABS.SUBSCRIPTIONS ? "btn-primary" : "btn-outline-primary"}`}
          onClick={() => setActiveTab(TABS.SUBSCRIPTIONS)}
        >
          Subscriptions
        </button>
        <button
          className={`btn ${activeTab === TABS.SIMULATOR ? "btn-primary" : "btn-outline-primary"}`}
          onClick={() => setActiveTab(TABS.SIMULATOR)}
        >
          Simulator
        </button>
      </div>
    );
  };

  const renderPricingTab = () => {
    return (
      <div>
        <div className="d-flex justify-content-between align-items-center mb-2">
          <div>
            <input
              className="form-control"
              placeholder="Search vehicle / category / model / city"
              value={fareSearch}
              onChange={(e) => setFareSearch(e.target.value)}
            />
          </div>
          <div className="d-flex gap-2">
            <button className="btn btn-outline-secondary" onClick={fetchFares} disabled={loadingFares}>
              Refresh
            </button>
            <button className="btn btn-primary" onClick={() => openFareModal(null)}>
              Add Rule
            </button>
          </div>
        </div>

        {faresError ? <div className="alert alert-danger">{faresError}</div> : null}
        {loadingFares ? <div>Loading...</div> : null}

        <div className="table-responsive">
          <table className="table table-striped">
            <thead>
              <tr>
                <th>City</th>
                <th>Vehicle</th>
                <th>Category</th>
                <th>Model</th>
                <th>Base</th>
                <th>Per KM</th>
                <th>Per Min</th>
                <th>Min Shift</th>
                <th>GST %</th>
                <th>Active</th>
                <th>Version</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filteredFares.map((r) => (
                <tr key={`${r.city_id}:${r.vehicle_type}`}>
                  <td>{r.city_id}</td>
                  <td>{r.vehicle_type}</td>
                  <td>{r.category}</td>
                  <td>{r.pricing_model}</td>
                  <td>{r.base_fare}</td>
                  <td>{r.pricing_model === "HOURLY" ? "-" : r.per_km_rate}</td>
                  <td>{r.per_minute_rate}</td>
                  <td>{r.pricing_model === "HOURLY" ? r.min_shift_hours ?? 1 : "-"}</td>
                  <td>{r.gst_percent}</td>
                  <td>{r.is_active ? "Yes" : "No"}</td>
                  <td>{r.version}</td>
                  <td>
                    <button className="btn btn-sm btn-outline-primary" onClick={() => openFareModal(r)}>
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderSubscriptionsTab = () => {
    return (
      <div>
        <div className="d-flex justify-content-between align-items-center mb-2">
          <h5 className="m-0">Subscription Plans</h5>
          <div className="d-flex gap-2">
            <button className="btn btn-outline-secondary" onClick={fetchPlans} disabled={loadingPlans}>
              Refresh
            </button>
            <button className="btn btn-primary" onClick={() => openPlanModal(null)}>
              Add/Update Plan
            </button>
          </div>
        </div>

        {plansError ? <div className="alert alert-danger">{plansError}</div> : null}
        {loadingPlans ? <div>Loading...</div> : null}

        <div className="table-responsive">
          <table className="table table-striped">
            <thead>
              <tr>
                <th>Name</th>
                <th>Price</th>
                <th>Validity Days</th>
                <th>Payout Speed</th>
                <th>Waivers</th>
                <th>Penalty Discount %</th>
                <th>Support</th>
                <th>Daily Limit (min)</th>
                <th>Commission Disc %</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {plans.map((p) => (
                <tr key={p.name}>
                  <td>{p.name}</td>
                  <td>{p.price}</td>
                  <td>{p.validity_days}</td>
                  <td>{p.payout_speed}</td>
                  <td>{p.cancellation_waiver_count}</td>
                  <td>{p.penalty_discount_percent}</td>
                  <td>{p.support_tier}</td>
                  <td>{p.daily_trip_time_limit_minutes}</td>
                  <td>{p.commission_discount_percent}</td>
                  <td>
                    <button className="btn btn-sm btn-outline-primary" onClick={() => openPlanModal(p)}>
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    );
  };

  const renderSimulatorTab = () => {
    return (
      <div>
        <div className="row">
          <div className="col-md-6">
            <div className="card p-3 mb-3">
              <h5>Simulator Inputs</h5>

              <div className="mb-2">
                <label className="form-label">City ID</label>
                <input className="form-control" value={simCityId} onChange={(e) => setSimCityId(e.target.value)} />
              </div>

              <div className="mb-2">
                <label className="form-label">Vehicle Type</label>
                <input
                  className="form-control"
                  value={simVehicleType}
                  onChange={(e) => setSimVehicleType(e.target.value)}
                  placeholder="auto / sedan / jcb"
                />
              </div>

              <div className="mb-2">
                <label className="form-label">Distance (km)</label>
                <input className="form-control" value={simDistKm} onChange={(e) => setSimDistKm(e.target.value)} />
              </div>

              <div className="mb-2">
                <label className="form-label">Time (min)</label>
                <input className="form-control" value={simTimeMin} onChange={(e) => setSimTimeMin(e.target.value)} />
              </div>

              <div className="form-check mb-3">
                <input
                  className="form-check-input"
                  type="checkbox"
                  checked={simConfirmedTime}
                  onChange={(e) => setSimConfirmedTime(e.target.checked)}
                  id="confirmedTimeCheck"
                />
                <label className="form-check-label" htmlFor="confirmedTimeCheck">
                  Confirm time for HOURLY vehicles
                </label>
              </div>

              <div className="d-flex gap-2">
                <button className="btn btn-primary" onClick={runSimulator} disabled={simLoading}>
                  Run
                </button>
                <button
                  className="btn btn-outline-secondary"
                  onClick={() => {
                    setSimVehicleType("auto");
                    setSimDistKm("5");
                    setSimTimeMin("0");
                    setSimConfirmedTime(false);
                    setSimError("");
                    setSimDisplay(null);
                    setSimBreakdown(null);
                  }}
                >
                  Scenario A (Auto)
                </button>
                <button
                  className="btn btn-outline-secondary"
                  onClick={() => {
                    setSimVehicleType("jcb");
                    setSimDistKm("5");
                    setSimTimeMin("0");
                    setSimConfirmedTime(false);
                    setSimError("");
                    setSimDisplay(null);
                    setSimBreakdown(null);
                  }}
                >
                  Scenario B (JCB)
                </button>
              </div>

              {simError ? <div className="alert alert-danger mt-3">{simError}</div> : null}
            </div>
          </div>

          <div className="col-md-6">
            <div className="card p-3 mb-3">
              <h5>Display Price</h5>
              {simLoading ? <div>Loading...</div> : null}
              {simDisplay ? (
                <div>
                  <div className="fs-4">
                    ₹{simDisplay.display_amount}
                    {simDisplay.unit === "HOURLY" ? "/hr" : ""}
                  </div>
                  <div>{simDisplay.label}</div>
                  {simDisplay.min_duration ? <div>Min: {simDisplay.min_duration}</div> : null}
                </div>
              ) : (
                <div className="text-muted">Run simulation to see result</div>
              )}
            </div>

            <div className="card p-3">
              <h5>Fintech / Breakdown</h5>
              {simBreakdown ? (
                <div>
                  <div>
                    Total: <strong>₹{simBreakdown.total_amount}</strong>
                  </div>
                  <div>
                    GST: ₹{simBreakdown.gst_amount} ({simBreakdown.gst_percent}%)
                  </div>
                  <div>Commission: ₹{simBreakdown?.commission?.amount}</div>
                  <div>
                    Plan: <strong>{simBreakdown?.subscription?.payout_speed ? "Gold" : "-"}</strong>
                  </div>
                  <div>
                    Payout Velocity: <strong>{simBreakdown?.subscription?.payout_speed || "-"}</strong>
                  </div>
                  <div className="mt-2">
                    <small className="text-muted">
                      For HOURLY vehicles, total is only computed when "Confirm time" is enabled.
                    </small>
                  </div>
                </div>
              ) : (
                <div className="text-muted">Run simulation to see breakdown</div>
              )}
            </div>
          </div>
        </div>
      </div>
    );
  };

  const renderFareModal = () => {
    if (!showFareModal) return null;
    const isHourly = fareDraft.pricing_model === "HOURLY";

    return (
      <div className="modal" style={{ display: "block", backgroundColor: "rgba(0,0,0,0.5)" }}>
        <div className="modal-dialog modal-lg">
          <div className="modal-content">
            <div className="modal-header">
              <h5 className="modal-title">{selectedFare ? "Edit Fare Rule" : "Add Fare Rule"}</h5>
              <button className="btn-close" onClick={() => setShowFareModal(false)}></button>
            </div>
            <div className="modal-body">
              {fareModalError ? <div className="alert alert-danger">{fareModalError}</div> : null}

              <div className="row">
                <div className="col-md-4 mb-2">
                  <label className="form-label">City</label>
                  <input
                    className="form-control"
                    value={fareDraft.city_id}
                    onChange={(e) => setFareDraft({ ...fareDraft, city_id: e.target.value })}
                  />
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Vehicle Type</label>
                  <input
                    className="form-control"
                    value={fareDraft.vehicle_type}
                    onChange={(e) => setFareDraft({ ...fareDraft, vehicle_type: e.target.value })}
                  />
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Category</label>
                  <select
                    className="form-select"
                    value={fareDraft.category}
                    onChange={(e) => setFareDraft({ ...fareDraft, category: e.target.value })}
                  >
                    <option value="PASSENGER">PASSENGER</option>
                    <option value="LOGISTICS">LOGISTICS</option>
                    <option value="CONSTRUCTION">CONSTRUCTION</option>
                  </select>
                </div>
              </div>

              <div className="row">
                <div className="col-md-4 mb-2">
                  <label className="form-label">Pricing Model</label>
                  <select
                    className="form-select"
                    value={fareDraft.pricing_model}
                    onChange={(e) => setFareDraft({ ...fareDraft, pricing_model: e.target.value })}
                  >
                    <option value="DISTANCE_TIME">DISTANCE_TIME</option>
                    <option value="HOURLY">HOURLY</option>
                  </select>
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Base Fare</label>
                  <input
                    className="form-control"
                    value={fareDraft.base_fare}
                    onChange={(e) => setFareDraft({ ...fareDraft, base_fare: e.target.value })}
                  />
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Per Minute Rate</label>
                  <input
                    className="form-control"
                    value={fareDraft.per_minute_rate}
                    onChange={(e) => setFareDraft({ ...fareDraft, per_minute_rate: e.target.value })}
                  />
                </div>
              </div>

              <div className="row">
                {!isHourly ? (
                  <div className="col-md-4 mb-2">
                    <label className="form-label">Per KM Rate</label>
                    <input
                      className="form-control"
                      value={fareDraft.per_km_rate}
                      onChange={(e) => setFareDraft({ ...fareDraft, per_km_rate: e.target.value })}
                    />
                  </div>
                ) : (
                  <div className="col-md-4 mb-2">
                    <label className="form-label">Min Shift Hours</label>
                    <input
                      className="form-control"
                      value={fareDraft.min_shift_hours}
                      onChange={(e) => setFareDraft({ ...fareDraft, min_shift_hours: e.target.value })}
                      placeholder="1"
                    />
                  </div>
                )}
                <div className="col-md-4 mb-2">
                  <label className="form-label">GST %</label>
                  <input
                    className="form-control"
                    value={fareDraft.gst_percent}
                    onChange={(e) => setFareDraft({ ...fareDraft, gst_percent: e.target.value })}
                  />
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Active</label>
                  <select
                    className="form-select"
                    value={fareDraft.is_active ? "true" : "false"}
                    onChange={(e) => setFareDraft({ ...fareDraft, is_active: e.target.value === "true" })}
                  >
                    <option value="true">true</option>
                    <option value="false">false</option>
                  </select>
                </div>
              </div>

              <div className="row">
                <div className="col-md-4 mb-2">
                  <label className="form-label">Commission Type</label>
                  <select
                    className="form-select"
                    value={fareDraft.commission_type}
                    onChange={(e) => setFareDraft({ ...fareDraft, commission_type: e.target.value })}
                  >
                    <option value="PERCENT">PERCENT</option>
                    <option value="FIXED">FIXED</option>
                  </select>
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Commission Value</label>
                  <input
                    className="form-control"
                    value={fareDraft.commission_value}
                    onChange={(e) => setFareDraft({ ...fareDraft, commission_value: e.target.value })}
                  />
                </div>
                <div className="col-md-4 mb-2">
                  <label className="form-label">Commission Cap</label>
                  <input
                    className="form-control"
                    value={fareDraft.commission_cap}
                    onChange={(e) => setFareDraft({ ...fareDraft, commission_cap: e.target.value })}
                  />
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-outline-secondary" onClick={() => setShowFareModal(false)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={saveFare} disabled={fareSaving}>
                {fareSaving ? "Saving..." : "Save"}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  const renderPlanModal = () => {
    if (!showPlanModal) return null;

    return (
      <div className="modal" style={{ display: "block", backgroundColor: "rgba(0,0,0,0.5)" }}>
        <div className="modal-dialog modal-lg">
          <div className="modal-content">
            <div className="modal-header">
              <h5 className="modal-title">Add / Update Plan</h5>
              <button className="btn-close" onClick={() => setShowPlanModal(false)}></button>
            </div>
            <div className="modal-body">
              {planModalError ? <div className="alert alert-danger">{planModalError}</div> : null}

              <div className="row">
                <div className="col-md-6 mb-2">
                  <label className="form-label">Name</label>
                  <input className="form-control" value={planDraft.name} onChange={(e) => setPlanDraft({ ...planDraft, name: e.target.value })} />
                </div>
                <div className="col-md-3 mb-2">
                  <label className="form-label">Price</label>
                  <input className="form-control" value={planDraft.price} onChange={(e) => setPlanDraft({ ...planDraft, price: e.target.value })} />
                </div>
                <div className="col-md-3 mb-2">
                  <label className="form-label">Validity Days</label>
                  <input className="form-control" value={planDraft.validity_days} onChange={(e) => setPlanDraft({ ...planDraft, validity_days: e.target.value })} />
                </div>
              </div>

              <div className="row">
                <div className="col-md-6 mb-2">
                  <label className="form-label">Payout Speed</label>
                  <select className="form-select" value={planDraft.payout_speed} onChange={(e) => setPlanDraft({ ...planDraft, payout_speed: e.target.value })}>
                    <option value="INSTANT_ON_START">INSTANT_ON_START</option>
                    <option value="DAILY_MIDNIGHT">DAILY_MIDNIGHT</option>
                  </select>
                </div>
                <div className="col-md-6 mb-2">
                  <label className="form-label">Support Tier</label>
                  <select className="form-select" value={planDraft.support_tier} onChange={(e) => setPlanDraft({ ...planDraft, support_tier: e.target.value })}>
                    <option value="BOT">BOT</option>
                    <option value="HUMAN_CALL">HUMAN_CALL</option>
                  </select>
                </div>
              </div>

              <div className="row">
                <div className="col-md-3 mb-2">
                  <label className="form-label">Cancellation Waivers</label>
                  <input className="form-control" value={planDraft.cancellation_waiver_count} onChange={(e) => setPlanDraft({ ...planDraft, cancellation_waiver_count: e.target.value })} />
                </div>
                <div className="col-md-3 mb-2">
                  <label className="form-label">Penalty Discount %</label>
                  <input className="form-control" value={planDraft.penalty_discount_percent} onChange={(e) => setPlanDraft({ ...planDraft, penalty_discount_percent: e.target.value })} />
                </div>
                <div className="col-md-3 mb-2">
                  <label className="form-label">Daily Limit (min)</label>
                  <input className="form-control" value={planDraft.daily_trip_time_limit_minutes} onChange={(e) => setPlanDraft({ ...planDraft, daily_trip_time_limit_minutes: e.target.value })} />
                </div>
                <div className="col-md-3 mb-2">
                  <label className="form-label">Commission Disc %</label>
                  <input className="form-control" value={planDraft.commission_discount_percent} onChange={(e) => setPlanDraft({ ...planDraft, commission_discount_percent: e.target.value })} />
                </div>
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-outline-secondary" onClick={() => setShowPlanModal(false)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={savePlan} disabled={planSaving}>
                {planSaving ? "Saving..." : "Save"}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="container-fluid">
      <AdminSidebar />
      <div className="container mt-4">
        <div className="d-flex justify-content-between align-items-center mb-3">
          <h3 className="m-0">Fare Management (Titanium)</h3>
        </div>

        {renderTabs()}

        {activeTab === TABS.PRICING ? renderPricingTab() : null}
        {activeTab === TABS.SUBSCRIPTIONS ? renderSubscriptionsTab() : null}
        {activeTab === TABS.SIMULATOR ? renderSimulatorTab() : null}

        {renderFareModal()}
        {renderPlanModal()}
      </div>
    </div>
  );
};

export default FareManagement;
