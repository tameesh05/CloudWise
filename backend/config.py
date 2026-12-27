"""Single source of truth for CloudWise's ABES CloudWise model parameters."""
TARGET_UTILISATION = 0.70
MIN_INSTANCES = 1
SCALE_UP_DELAY_HOURS = 1
MONTH_HOURS = 720
MONTH_DAYS = 30
HOURS_PER_DAY = 24
RATE_CARD = {
    "iaas": {
        "small": {"name": "IaaS VM Small", "vcpu": 2, "ram_gb": 4, "rate_per_hour": 4, "capacity_rps": 100},
        "medium": {"name": "IaaS VM Medium", "vcpu": 4, "ram_gb": 8, "rate_per_hour": 8, "capacity_rps": 200},
        "large": {"name": "IaaS VM Large", "vcpu": 8, "ram_gb": 16, "rate_per_hour": 16, "capacity_rps": 400},
        "reserved_discount": 0.40,
    },
    "paas": {"name": "PaaS app instance", "rate_per_hour": 6, "capacity_rps": 150, "scale_step": 1},
    "saas": {"name": "SaaS subscription", "rate_per_user_month": 150, "capacity_rps": None},
    "on_premise": {"name": "On-premise server", "rate_card_vm": "large", "purchase_cost": 240000, "amortization_months": 36, "monthly_power_upkeep": 3000},
    "storage_per_gb_month": 2,
    "transfer_out_per_gb": 5,
}

# Explainable recommendation thresholds used by backend/estimator.py.
RECOMMENDATION_THRESHOLDS = {
    "saas_min_users": 1000,
    "saas_max_peak_rps": 150,
    "public_peak_rps": 400,
    "public_min_users": 5000,
}
