# 1. Project overview

**CloudWise** · Tameesh Gupta · Roll number **2500320101217** · **Problem 2** (course 25VA302)

Estimate cloud costs, compare deployment choices, and model hourly elasticity.

# 2. System parameters

All system parameters and recommendation thresholds live in [`backend/config.py`](backend/config.py): target utilization 70% (0.70); minimum 1 instance every hour; scale-up delay 1 hour; instance count `max(1, ceil(requests_per_second / (instance_capacity * target_utilisation)))`; month 30 days / 720 hours. Recommendation thresholds: SaaS at 1,000+ users with peak at or below 150 req/s; Public deployment above 400 req/s or at 5,000+ users when campus residency and OS-control rules do not take priority.

| Rate card item | Price and capacity |
|---|---|
| IaaS VM Small | 2 vCPU, 4 GB, ₹4/hour, 100 req/s |
| IaaS VM Medium | 4 vCPU, 8 GB, ₹8/hour, 200 req/s |
| IaaS VM Large | 8 vCPU, 16 GB, ₹16/hour, 400 req/s |
| Reserved IaaS | 40% discount; reserved fleet billed for all 720 hours/month |
| PaaS app instance | ₹6/hour, 150 req/s, one instance added per scale step |
| SaaS subscription | ₹150/user/month, unlimited capacity |
| On-premise server | VM Large capacity; ₹240,000 purchase amortized over 36 months + ₹3,000/month power and upkeep |
| Storage | ₹2/GB-month |
| Data transfer out | ₹5/GB |

# 3. Technical architecture

See [`architecture.png`](architecture.png) or [`architecture.svg`](architecture.svg) for the architecture diagram. The responsive HTML/CSS/JavaScript frontend runs on Vercel Hobby (PaaS: it serves the static app without managing servers). The stateless Python FastAPI backend runs on Render Free (PaaS: the platform builds and runs the web service). MongoDB Atlas M0 (managed database service / DBaaS) persists scenarios; no separate object storage is needed. The backend reads its model parameters from `backend/config.py`; the frontend sends estimates to the API instead of maintaining a second pricing calculator. CloudWise recommends one service model and one deployment model from the workload inputs; IaaS, PaaS and SaaS options are compared using the same cost model so the decision stays inspectable.

# 4. Proof of zero cost

- Intended free tiers: Render Free web service, MongoDB Atlas M0, and Vercel Hobby.
- No payment card was entered during this project setup and no paid plan was started. No paid services are required to run the local estimator.
- Provider plans, quotas and account eligibility can change; confirm the current limits in each provider account before deployment.

# 5. Scaling to 800 users

The first limit is likely the Render free backend's available CPU, memory, cold-start behavior or request quota; the exact limit depends on the provider's current free plan and workload. The estimate API is stateless, so multiple backend instances can serve requests behind a platform load balancer. The simulated 70% target utilization and one-hour scale-up delay show the fleet needed for traffic, but do not themselves autoscale the deployed Render service. MongoDB stores scenarios separately from the API process. At 800 users, use the measured peak req/s from the 24-hour curve to size instances; user count alone is not a throughput measurement. If free-tier limits are exceeded, move to an elastic/serverless or paid plan after measuring demand.

# 6. Setup and API

1. Install Python 3.11+ and Node.js 20+.
2. Copy `.env.example` to `.env` and set `MONGODB_URI` to an Atlas database user connection string. Keep `.env` private.
3. Install and run the backend from the project root:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn backend.main:app --reload
   ```

4. Serve `frontend/` on port 5173 (for example `npx serve frontend -l 5173`). `frontend/config.js` selects `http://127.0.0.1:8000` on localhost and `https://cloudwise-api-231v.onrender.com` on the deployed frontend.

Environment keys in `.env.example`: `MONGODB_URI`, `MONGODB_DATABASE`, `CORS_ORIGINS`.

| Method and path | Purpose |
|---|---|
| `GET /health` | Returns roll number, problem number and current short commit SHA |
| `POST /api/estimate` | Accepts workload JSON; returns workload, recommendations, cost breakdown, elasticity simulation and bonus calculations |
| `POST /api/scenarios` | Saves a scenario to MongoDB Atlas |
| `GET /api/scenarios` | Lists the latest 100 saved scenarios |
| `GET /api/scenarios/{id}` | Reads a saved scenario |

Estimate request shape:

```json
{"name":"Campus ERP","users":800,"traffic_curve":[0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],"storage_gb":100,"data_out_gb":200,"os_control_needed":false,"data_stays_on_campus":false}
```

# 7. Important links

- Live frontend: `https://cloudwise-five-lovat.vercel.app`
- Health endpoint: `https://cloudwise-api-231v.onrender.com/health`
- GitHub repository: `https://github.com/tameesh05/CloudWise`
- Demo video: [CloudWise — ABES Cloud Hackathon 2026 Problem 2 Demo](https://youtu.be/mGY2dsGCXL8) (Unlisted)

## Connect MongoDB Atlas, Render and Vercel

1. **MongoDB Atlas:** create an M0 cluster, create a database user, allow the Render service to connect in Network Access, and copy the driver connection string. Replace its username/password placeholders in the Atlas dashboard; do not paste it into Git. Put it in Render as `MONGODB_URI` and set `MONGODB_DATABASE=cloudwise`.
2. **Render:** create a new Web Service from the GitHub repository (or use the included `render.yaml`). Set root directory to the repository root, runtime Python, build command `pip install -r requirements.txt`, start command `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, health path `/health`, and environment variables `MONGODB_URI`, `MONGODB_DATABASE`, and `CORS_ORIGINS`. Set `CORS_ORIGINS` to the exact Vercel frontend origin after deployment.
3. **Vercel:** import the same repository, set the project root directory to `frontend`, and deploy the static site. The included `vercel.json` provides scenario-route rewrites. Edit `frontend/config.js` to set `window.CLOUDWISE_API` to the deployed Render service origin, then redeploy.
4. Verify the Render `/health` response and open the frontend. Calculate and save a scenario; confirm that `/api/scenarios` returns it and that its `/scenario/{id}` URL opens.

# 8. Declaration

This is an individual project by Tameesh Gupta. AI tools were used to assist with planning, code drafting and implementation; the student should review, understand and be prepared to explain all submitted work.
