# OptiBox — Box Selection System

[![Django CI](https://github.com/AkashSarkate/box-selection-system/actions/workflows/ci.yml/badge.svg)](https://github.com/AkashSarkate/box-selection-system/actions/workflows/ci.yml)

A Django web application and REST API that selects the lowest-cost active shipping box capable of holding an order, accounting for 3D item rotations, weight limits, a 10% fragile volume buffer, and multi-item shelf packing.

---

## Features

- **3D Orientation Checks:** Evaluates unique permutations of `(L, W, H)` (up to 6 orientations per item) against active box dimensions.
- **3D Shelf-Packing Heuristic:** Uses a First-Fit Decreasing (FFD) layer/row heuristic (`PackingEngine.fit_3d_shelf_packing`) to simulate packing multiple items into a box.
- **Weight & Fragile Safeguards:** Rejects boxes exceeding `max_weight` and applies a 10% volumetric buffer (`buffer_ratio = 1.10`) when any item is marked `is_fragile`.
- **Cost Optimization:** Ranks fitting boxes by ascending `cost`, breaking ties by highest space `utilization`.
- **Rule-Based Recommendation Assistant:** `AIRecommendationAssistant` generates deterministic packing instructions, utilization metrics, an efficiency score, and cost savings vs. the next-cheapest fitting box (no external LLM calls).
- **Dashboard & Inventory UI:** Manage products, shipping boxes, and customer orders with live box evaluations.
- **REST API:** `POST /api/recommend-box/` accepts database product IDs, an existing `order_id`, or ad-hoc `custom_items`.

---

## Tech Stack

- **Backend:** Python 3.10+, Django 4.2
- **Database:** SQLite (default for local development; `db.sqlite3` is gitignored)
- **Frontend:** Django Templates, CSS
- **CI:** GitHub Actions (`.github/workflows/ci.yml`)

---

## Data Model (`packing/models.py`)

- **`Product`:** `name`, `sku`, `length`, `width`, `height` (cm), `weight` (kg), `is_fragile`
- **`Box`:** `name`, `code`, `length`, `width`, `height` (cm), `max_weight` (kg), `cost`, `is_active`
- **`Order`:** `order_number`, `customer_name`, `status`
- **`OrderItem`:** `order` (FK), `product` (FK), `quantity`
- **`PackingRecommendation`:** Audit log storing selected box, weight, volume, utilization, and serialized insights.

---

## Setup Steps

```bash
# 1. Clone the repository
git clone https://github.com/AkashSarkate/box-selection-system.git
cd box-selection-system

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables (optional for local dev; see .env.example)
export DJANGO_DEBUG=True
export DJANGO_SECRET_KEY="$(python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())')"

# 5. Run migrations and load sample catalog/boxes
python3 manage.py migrate
python3 manage.py seed_data

# 6. Start the development server
python3 manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## Running Tests

```bash
python3 manage.py check
python3 manage.py test packing --noinput -v 2
```

Tests cover 3D orientation counts, single-item rotation, multi-item shelf packing, weight limits, fragile buffering, inactive boxes, cost tie-breaking, rule-based assistant insights, HTML views, and API error/success responses.

---

## REST API

### `POST /api/recommend-box/`

**By database products:**
```json
{
  "items": [
    { "product_id": 1, "quantity": 2 },
    { "product_id": 3, "quantity": 1 }
  ]
}
```

**By existing order ID:**
```json
{
  "order_id": 1
}
```

**By ad-hoc dimensions:**
```json
{
  "custom_items": [
    { "name": "Custom Component", "length": 25.0, "width": 15.0, "height": 10.0, "weight": 2.5, "is_fragile": true }
  ]
}
```

Returns `200 OK` with `selected_box`, `total_weight_kg`, `total_volume_cm3`, `has_fragile_items`, `ai_insights`, `valid_boxes`, and `rejected_boxes` (with rejection reasons). Returns `400`, `404`, or `405` on invalid payloads, missing IDs, or non-POST requests.

---

## Screenshots

### Dashboard & Interactive Simulator
![OptiBox Dashboard](./docs/screenshots/dashboard.png)

### Live Box Recommendation Output
![OptiBox Recommendation Result](./docs/screenshots/recommendation.png)

### Box Inventory & Costs
![OptiBox Box Inventory](./docs/screenshots/boxes.png)

---

## Design Decisions & Limitations

- **Deterministic "AI" assistant:** `AIRecommendationAssistant` uses transparent rule-based scoring and text templates rather than calling a paid/external LLM API, keeping recommendations fast, predictable, and zero-cost.
- **Greedy shelf heuristic:** `fit_3d_shelf_packing` is a First-Fit Decreasing layer heuristic rather than an exact 3D bin-packing solver, so edge-case combinations may miss a tighter optimal arrangement.
- **Volumetric fragile buffer:** Fragile orders apply a `1.10x` buffer to total volume rather than inflating each item's bounding box dimensions, so `fit_3d_shelf_packing` still packs unbuffered item dimensions.
- **CSRF exemption on API route:** `POST /api/recommend-box/` is decorated with `@csrf_exempt` for easier programmatic calls; production deployments should add token authentication and rate limiting.
- **Default SQLite database:** Suitable for local development and testing; configure PostgreSQL/MySQL for concurrent production workloads.

## Project Notes

Additional build notes and prior outputs are organized under [`docs/`](./docs/).
