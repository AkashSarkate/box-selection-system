# AI Usage Log & Disclosure (`AI_USAGE.md`)

This document discloses all details regarding the AI tools, prompts, accepted suggestions, rejected/modified code snippets, AI mistakes caught, and human verification steps performed during the design and development of the **AI-Assisted Box Selection System**.

---

## 1. AI Tools Used
- **AI Model & Interface**: Gemini 3.6 Flash (High) via Antigravity Agentic Pair Programming Assistant.
- **Role**: Architectural brainstorming, pair programming, 3D bin packing algorithm implementation, test suite generation, and CSS design system generation.

---

## 2. Prompts Given

### Prompt 1: Initial Requirements Analysis & System Planning
> *"Python/Django Hiring Assignment: AI-Assisted Box Selection System. We operate an ecommerce platform. When a customer places an order, the warehouse team needs to know which shipping box should be used. Each product has dimensions and weight. Each box has internal dimensions, maximum weight capacity, and cost. Your task is to design and build a small Django-based system that recommends the most suitable box for an order."*

### Prompt 2: Algorithm & 3D Packing Design
> *"Design a robust 3D box recommendation algorithm in Python that handles item 3D rotations across 6 permutations, evaluates total weight limits, applies a 10% volumetric buffer for fragile products, uses First-Fit Decreasing shelf packing for multi-item orders, and optimizes for minimum box cost."*

### Prompt 3: AI Assistant & UI Integration
> *"Create an AI recommendation assistant module that converts algorithm metrics into step-by-step warehouse operator guidance, volume utilization meters, and cost savings. Build a modern dark-mode glassmorphism web dashboard with an interactive box simulator."*

### Prompt 4: Comprehensive Test Suite & Automation
> *"Create Django test cases covering 3D rotation, weight violations, multi-item packaging, fragile buffering, cost optimization, and API endpoint integration. Capture test execution into `TEST_OUTPUT.md`."*

---

## 3. Output Accepted
- **Django Data Models (`packing/models.py`)**: `Product`, `Box`, `Order`, `OrderItem`, and `PackingRecommendation` schema structure.
- **Core Recommendation Engine (`packing_engine.py`)**:
  - `get_orientations()` method generating 6 spatial permutations.
  - `evaluate_box_suitability()` function checking weight bounds, volume bounds, and 3D shelf packing.
- **AI Operator Insights (`ai_assistant.py`)**: Structured advice generation, efficiency scoring, and fragile warnings.
- **Interactive Simulator Front-end**: Async JavaScript `fetch()` script connecting HTML controls directly to `/api/recommend-box/`.

---

## 4. Output Rejected or Modified

1. **Method Signature Syntax Error in Model**:
   - *AI Draft*: `def total_weight((self)) -> float:` (invalid double parenthesis syntax).
   - *Modification*: Corrected to standard `def total_weight(self) -> float:`.

2. **Test Discovery Directory Structure**:
   - *AI Draft*: Placed test file under `packing/tests/test_packing.py` without proper module configuration, causing Django runner `ImportError: 'tests' module incorrectly imported`.
   - *Modification*: Flattened test suite directly to `packing/tests.py`, allowing Django's native test discovery to run smoothly.

3. **3D Shelf Packing Layer Advancement Logic**:
   - *AI Draft*: Initial heuristic did not reset `curr_x` when creating a new shelf layer (`curr_z + shelf_h`).
   - *Modification*: Updated `fit_3d_shelf_packing()` so that when a new Z layer is started, `curr_x` resets to item length (`il`) and `curr_y` resets to `0.0`.

---

## 5. Mistakes Made by the AI

1. **Syntax Typos**: Generated duplicate parenthetical parameters in Python methods (`(self)` vs `((self))`).
2. **Directory Structure Assumptions for Django Test Discovery**: Assumed Django test runner would automatically find nested `packing/tests/test_packing.py` without an explicit `__init__.py` export structure.
3. **Background Process Locking**: Launched terminal test commands in background mode without redirecting standard input/output streams, causing background subshell waiting. Fixed by executing test suite with `--noinput` and redirecting output directly to `TEST_OUTPUT.md`.

---

## 6. How Final Code Was Verified

1. **Automated Unit & Integration Testing**:
   - Executed `python3 manage.py test packing --noinput -v 2`.
   - Verified that all 9 test cases passed in 0.016 seconds with 0 errors.

2. **Manual Browser & UI Testing**:
   - Interacted with the dashboard at `http://127.0.0.1:8000/`.
   - Added products and shipping boxes through management forms.
   - Tested real-time box recommendation calculator with multiple product combinations, checking rotation behavior and fragile buffer application.

3. **API Validation**:
   - Submitted JSON HTTP POST requests to `/api/recommend-box/` with single, multiple, and custom items.
   - Verified structure of JSON responses, status codes, and error handlers for non-existent product IDs.
