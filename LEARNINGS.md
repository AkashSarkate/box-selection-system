# Developer Learnings (`LEARNINGS.md`)

*Reflection on engineering insights, algorithmic trade-offs, and practical lessons learned while building the Box Selection System.*

---

## 1. Algorithmic Realities of 3D Bin Packing
Building a box recommendation system highlights the classic **3D Bin Packing Problem (3D-BPP)**, which is known to be NP-hard. In production e-commerce environments, finding the theoretically perfect optimal packing for arbitrary 3D shapes can become computationally prohibitive as item count grows.

- **Orientation Permutations**: Testing all 6 spatial rotations (`L×W×H`, `L×H×W`, `W×L×H`, `W×H×L`, `H×L×W`, `H×W×L`) is fast for individual items ($O(1)$ constant time operations), but combining multi-item orientations exponentially expands the search space.
- **Heuristics over Brute Force**: Implementing the **First-Fit Decreasing (FFD) Shelf Packing** heuristic provides an excellent balance: sorting items by volume descending and placing them in 3D shelf layers achieves near-optimal space utilization in $O(N \log N)$ time, making real-time warehouse recommendation instantaneous without UI latency.

---

## 2. Practical E-Commerce Shipping Constraints
Through designing domain models and algorithms for shipping box selection, several real-world operational constraints became evident:

- **Volumetric Buffer for Fragile Goods**: Box fit cannot rely purely on item dimensions. Fragile items (such as glassware or electronics) require additional volume for bubble wrap, foam, or air cushions. Factoring a 10% safety buffer directly into volume calculations prevents warehouse packing failures.
- **Weight vs Volume Decoupling**: A box can have massive volume capacity but a low maximum weight rating. Heavy items like dumbbells or metal hardware violate weight limits long before filling the physical box space. Evaluating weight constraints *before* costly 3D spatial checks acts as an effective short-circuit optimization.
- **Cost Minimization Objective**: The objective function isn't simply "find the box with smallest volume", but rather "find the box with the **lowest monetary unit cost ($)**". A larger lightweight box produced at higher volume might occasionally cost less than a heavy-duty compact box. Sorting valid candidates by cost ensures direct bottom-line savings for warehouse operations.

---

## 3. Django Architecture & API Integration
- **Separation of Concerns**: Keeping business logic (3D rotation math and bin packing heuristics) cleanly inside standalone Python service classes (`PackingEngine`, `AIRecommendationAssistant`) decoupled from Django views (`views.py`) made unit testing straightforward and reusable for both HTML web views and JSON API endpoints.
- **Audit Logging for Operational Visibility**: Storing evaluation snapshots in `PackingRecommendation` models allows warehouse managers to audit box selection history, track average volume utilization metrics over time, and fine-tune box inventory ordering.

---

## 4. Effective AI Pair Programming
Pairing with AI tools demonstrated that while LLMs excel at generating starter boilerplate, visual CSS styles, and algorithm skeletons, **human engineering oversight is essential** for:
- Spotting subtle state mutation bugs in spatial packing loops (e.g. resetting coordinates when advancing 3D shelf layers).
- Configuring framework-specific test runner paths and resolving module import conflicts.
- Defining rigorous boundary conditions for edge cases (e.g. handling oversized items that exceed all standard boxes).
