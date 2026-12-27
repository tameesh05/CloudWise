import math
from . import config

def instances_for(rps, capacity):
    return max(config.MIN_INSTANCES, math.ceil(max(0, rps) / (capacity * config.TARGET_UTILISATION)))

def recommend(w):
    peak = max(w["traffic_curve"])
    if w["data_stays_on_campus"]:
        deployment, why_d = "Private", "Your data must stay on campus, so a private deployment keeps the workload within your campus boundary."
    elif w["os_control_needed"]:
        deployment, why_d = "Hybrid", "OS-level control points to IaaS; a hybrid deployment keeps controlled workloads private and allows public capacity for peaks."
    elif peak > config.RECOMMENDATION_THRESHOLDS["public_peak_rps"] or w["users"] >= config.RECOMMENDATION_THRESHOLDS["public_min_users"]:
        deployment, why_d = "Public", "High peak demand or user count benefits from elastic public capacity."
    else:
        deployment, why_d = "Community", "A shared community environment is a cost-conscious fit for this moderate workload."
    if w["os_control_needed"]:
        service, why_s = "IaaS", "OS-level control is required, which needs virtual machines."
    elif w["users"] >= config.RECOMMENDATION_THRESHOLDS["saas_min_users"] and peak <= config.RECOMMENDATION_THRESHOLDS["saas_max_peak_rps"]:
        service, why_s = "SaaS", "At 1,000+ users with a peak no higher than 150 req/s, per-user SaaS is the simplest managed option."
    elif peak > config.RECOMMENDATION_THRESHOLDS["saas_max_peak_rps"]:
        service, why_s = "IaaS", "Peak demand exceeds one PaaS instance's 150 req/s capacity, so VM sizing offers more control over capacity."
    else:
        service, why_s = "PaaS", "Without OS control and with a peak at or below 150 req/s, managed PaaS fits this workload."
    return {"service_model": service, "deployment_model": deployment, "service_reason": why_s, "deployment_reason": why_d}

def estimate(w):
    curve = w["traffic_curve"]
    if len(curve) != config.HOURS_PER_DAY or any(v < 0 for v in curve):
        raise ValueError("traffic_curve must contain 24 non-negative hourly req/s values")
    storage = w["storage_gb"] * config.RATE_CARD["storage_per_gb_month"]
    transfer = w["data_out_gb"] * config.RATE_CARD["transfer_out_per_gb"]
    peak = max(curve)
    sizes = config.RATE_CARD["iaas"]
    vm = next((v for v in (sizes["small"], sizes["medium"], sizes["large"]) if peak <= v["capacity_rps"] * config.TARGET_UTILISATION), sizes["large"])
    iaas_hourly = [instances_for(x, vm["capacity_rps"]) * vm["rate_per_hour"] for x in curve]
    demand_iaas = sum(iaas_hourly) * config.MONTH_DAYS
    peak_iaas = instances_for(peak, vm["capacity_rps"]) * vm["rate_per_hour"] * config.MONTH_HOURS
    reserved_compute = instances_for(peak, vm["capacity_rps"]) * vm["rate_per_hour"] * (1-config.RATE_CARD["iaas"]["reserved_discount"]) * config.MONTH_HOURS
    paas = config.RATE_CARD["paas"]
    paas_hourly = [instances_for(x, paas["capacity_rps"]) * paas["rate_per_hour"] for x in curve]
    fixed_paas = instances_for(peak, paas["capacity_rps"]) * paas["rate_per_hour"] * config.MONTH_HOURS
    onprem = config.RATE_CARD["on_premise"]
    onprem_compute = onprem["purchase_cost"] / onprem["amortization_months"] + onprem["monthly_power_upkeep"]
    rows = []
    for key, label, compute in [
        ("on_demand_iaas", f"On-Demand IaaS · {vm['name']}", demand_iaas),
        ("reserved_iaas", f"Reserved IaaS · {vm['name']}", reserved_compute),
        ("paas", "PaaS", sum(paas_hourly)*config.MONTH_DAYS),
        ("saas", "SaaS", w["users"]*config.RATE_CARD["saas"]["rate_per_user_month"]),
        ("on_premise", "On-Premise", onprem_compute),
    ]:
        rows.append({"key":key,"name":label,"compute":round(compute,2),"storage":round(storage,2),"transfer":round(transfer,2),"total":round(compute+storage+transfer,2)})
    needed = [instances_for(x, vm["capacity_rps"]) for x in curve]
    # A scale-up requested in hour h is ready in hour h+1. Assume an initial minimum fleet is warm.
    served = [min(needed[0], config.MIN_INSTANCES)]
    for previous_need, n in zip(needed, needed[1:]):
        # A scale request from the previous hour becomes available now.
        served.append(min(n, max(served[-1], previous_need)))
    breaches = [i for i,(r,n) in enumerate(zip(curve,served)) if r > n*vm["capacity_rps"]*config.TARGET_UTILISATION]
    fixed_count = max(needed)
    fixed_cost = fixed_count*vm["rate_per_hour"]*config.MONTH_HOURS
    scaled_cost = sum(needed)*vm["rate_per_hour"]*config.MONTH_DAYS
    waste = (fixed_count*config.HOURS_PER_DAY-sum(needed))/(fixed_count*config.HOURS_PER_DAY)*100 if fixed_count else 0
    best_mix=min((n*vm["rate_per_hour"]*(1-config.RATE_CARD["iaas"]["reserved_discount"])*config.MONTH_HOURS + sum(max(0,k-n) for k in needed)*vm["rate_per_hour"]*config.MONTH_DAYS,n) for n in range(fixed_count+1))
    cloud_total=demand_iaas+storage+transfer
    break_even_month=math.floor(onprem["purchase_cost"]/(cloud_total-onprem["monthly_power_upkeep"]))+1 if cloud_total>onprem["monthly_power_upkeep"] else None
    return {"workload":w,"recommendation":recommend(w),"cost_comparison":rows,"elasticity":{"instance_size":vm["name"],"capacity_rps":vm["capacity_rps"],"instances_needed":needed,"instances_serving":served,"fixed_peak_instances":fixed_count,"over_provisioning_waste_percent":round(waste,1),"monthly_fixed_peak_compute":round(fixed_cost,2),"monthly_scaled_compute":round(scaled_cost,2),"money_saved_by_scaling":round(fixed_cost-scaled_cost,2),"sla_breach_hours":breaches},"break_even":{"on_premise_monthly":round(onprem_compute,2),"cloud_monthly":round(cloud_total,2),"on_premise_purchase_cost":onprem["purchase_cost"],"on_premise_monthly_upkeep":onprem["monthly_power_upkeep"],"first_month_on_premise_cheaper":break_even_month},"mixed_plan":{"reserved_instances":best_mix[1],"on_demand_peak_instances":max(0,fixed_count-best_mix[1]),"monthly_compute":round(best_mix[0],2),"note":"Cheapest fleet mix found by checking each reserved base fleet size from zero to peak; residual hourly demand uses on-demand instances."}}
