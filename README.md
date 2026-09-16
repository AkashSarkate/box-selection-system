# OptiBox AI — AI-Assisted Box Selection System

An intelligent, Django-powered e-commerce box recommendation engine that automatically selects the most cost-effective shipping box for customer orders based on 3D spatial dimensions, item weight constraints, volumetric cushioning buffers, and box costs.

---

## 🌟 Key Features

1. **3D Spatial Rotation Engine**: Evaluates all 6 possible 3D orientations (`L×W×H`, `L×H×W`, `W×L×H`, `W×H×L`, `H×L×W`, `H×W×L`) for each product to ensure accurate spatial fit inside shipping boxes.
2. **First-Fit Decreasing (FFD) 3D Shelf Packing**: Multi-item 3D shelf packing heuristic algorithm to simulate stacking and layer layout within box dimensions.
3. **Weight & Cushioning Safeguards**: Rejects boxes exceeding max load capacity and automatically applies a 10% volumetric safety buffer for fragile items.
4. **Cost Optimization**: Ranks all candidate fitting boxes by unit cost ($) to select the absolute cheapest box that safely accommodates the order.
5. **AI Recommendation Assistant**: Generates human-readable warehouse packing steps, volume utilization meters, weight ratio warnings, and cost-savings breakdowns.
6. **Modern Dark-Mode Dashboard**: Interactive Web UI featuring live box simulation, product catalog management, box inventory controls, and customer order workflows.
7. **RESTful API Endpoint**: `/api/recommend-box/` for programmatic box recommendation integration with external WMS / ERP applications.

---

## 🏗️ System Architecture & Data Model

```
 ┌──────────────────────┐        ┌───────────────────────────┐        ┌──────────────────────────────┐
 │   Customer Order     │ ──────>│  3D Box Selection Engine  │ ──────>│  AI Recommendation Assistant │
 │ (Products & Quantity)│        │ (Rotation, Weight, Cost)  │        │ (Rationale, Instructions)    │
 └──────────────────────┘        └───────────────────────────┘        └──────────────────────────────┘
                                               │
                                               ▼
                                 ┌───────────────────────────┐
                                 │ Recommended Shipping Box  │
                                 │   + Utilization Metrics   │
                                 └───────────────────────────┘
```

### Models (`packing/models.py`)
- **`Product`**: `name`, `sku`, `length`, `width`, `height` (cm), `weight` (kg), `is_fragile`
- **`Box`**: `name`, `code`, `length`, `width`, `height` (cm), `max_weight` (kg), `cost` ($), `is_active`
- **`Order`**: `order_number`, `customer_name`, `status`
- **`OrderItem`**: `order` (FK), `product` (FK), `quantity`
- **`PackingRecommendation`**: Audit log of box evaluations, volume utilization, and AI explanations.

---

## 🚀 Quick Start Guide

### 1. Requirements
- Python 3.10+
- Django 4.2+

### 2. Setup & Installation
```bash
# Navigate to project directory
cd /home/akash/.gemini/antigravity/scratch/box_selection_system

# Apply database migrations
python3 manage.py migrate

# Seed sample box inventory and product catalog
python3 manage.py seed_data
```

### 3. Run Development Server
```bash
python3 manage.py runserver 0.0.0.0:8000
```
Open your browser at `http://127.0.0.1:8000/` to access the interactive dashboard.

---

## 🧪 Running Unit & Integration Tests

The test suite covers single items, 3D rotations, weight limit violations, multi-item bundles, fragile buffers, cost minimization, and API endpoints.

```bash
# Run all tests
python3 manage.py test packing --noinput -v 2

# Output is saved in TEST_OUTPUT.md
```

---

## 📡 REST API Documentation

### POST `/api/recommend-box/`

**Request Body (Database Products)**:
```json
{
  "items": [
    { "product_id": 1, "quantity": 2 },
    { "product_id": 3, "quantity": 1 }
  ]
}
```

**Request Body (Custom Ad-hoc Dimensions)**:
```json
{
  "custom_items": [
    { "name": "Custom Component", "length": 25.0, "width": 15.0, "height": 10.0, "weight": 2.5, "is_fragile": true }
  ]
}
```

**Response Sample**:
```json
{
  "status": "success",
  "recommendation_id": 1,
  "selected_box": {
    "id": 2,
    "name": "Medium Shipping Box",
    "code": "BOX-MED-01",
    "cost": 1.85,
    "dimensions": "30.0x20.0x15.0 cm",
    "max_weight": 7.5
  },
  "total_weight_kg": 3.4,
  "total_volume_cm3": 4500.0,
  "has_fragile_items": true,
  "ai_insights": {
    "summary": "Recommended Box: Medium Shipping Box ($1.85)",
    "rationale": "Box 'Medium Shipping Box' (BOX-MED-01) selected as the most cost-effective option at $1.85...",
    "packing_instructions": [
      "1. Place the heaviest or largest base items at the bottom of the box.",
      "⚠️ FRAGILE ITEM DETECTED: Use bubble wrap / air cushions around fragile components."
    ],
    "efficiency_score": 78.5,
    "cost_savings": 1.55
  }
}
```
