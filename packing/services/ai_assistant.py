from typing import Dict, Any


class AIRecommendationAssistant:
    """
    AI Assistant that generates human-readable warehouse guidance,
    packing efficiency scores, and cost optimization explanations.
    """

    @classmethod
    def generate_insights(cls, recommendation_result: Dict[str, Any]) -> Dict[str, Any]:
        selected = recommendation_result.get("selected_box")
        selected_details = recommendation_result.get("selected_box_details")
        valid_boxes = recommendation_result.get("valid_boxes", [])
        total_weight = recommendation_result.get("total_weight", 0.0)
        total_vol = recommendation_result.get("total_vol", recommendation_result.get("total_volume", 0.0))
        has_fragile = recommendation_result.get("has_fragile", False)
        items = recommendation_result.get("items", [])

        if not selected:
            return {
                "summary": "⚠️ No suitable box fits the current order parameters.",
                "rationale": "All active inventory boxes failed either 3D spatial dimensions or maximum weight restrictions.",
                "packing_instructions": [
                    "Split order into multiple shipments or request custom pallet packaging.",
                    "Verify item dimensions for accuracy.",
                ],
                "efficiency_score": 0,
                "cost_savings": 0.0,
                "fragile_warning": has_fragile,
            }

        utilization = selected_details.get("utilization", 0.0)
        cost = float(selected.cost)
        weight_ratio = (total_weight / selected.max_weight * 100) if selected.max_weight > 0 else 0

        # Calculate efficiency score (weighted mix of volume utilization and weight utilization)
        efficiency_score = round(min(100.0, (utilization * 0.6 + weight_ratio * 0.4)), 1)

        # Cost savings calculation compared to second best candidate or larger box
        cost_savings = 0.0
        if len(valid_boxes) > 1:
            second_cheapest = valid_boxes[1]["cost"]
            cost_savings = round(second_cheapest - cost, 2)

        # Generate intelligent rationale
        rationale = (
            f"Box '{selected.name}' ({selected.code}) selected as the most cost-effective option at ${cost:.2f}. "
            f"It accommodates total volume ({total_vol:.1f} cm³) with {utilization:.1f}% space utilization "
            f"and total weight ({total_weight:.2f} kg) within capacity limit ({selected.max_weight:.2f} kg)."
        )

        # Generate operator step-by-step packing instructions
        instructions = []

        if len(items) > 1:
            instructions.append("1. Place the heaviest or largest base items at the bottom of the box.")
            instructions.append("2. Fill adjacent space with lighter products, keeping weight evenly distributed.")
        else:
            instructions.append("1. Center the product inside the box.")

        if has_fragile:
            instructions.append("⚠️ FRAGILE ITEM DETECTED: Use bubble wrap / air cushions around fragile components. A 10% volume safety buffer has been automatically allocated.")

        if utilization < 50.0:
            instructions.append("💡 Note: Volume utilization is under 50%. Fill remaining void with eco-friendly kraft paper padding to prevent item movement during transit.")
        else:
            instructions.append("✅ Optimal fit: Minimal extra void fill required.")

        return {
            "summary": f"Recommended Box: {selected.name} (${cost:.2f})",
            "rationale": rationale,
            "packing_instructions": instructions,
            "efficiency_score": efficiency_score,
            "cost_savings": cost_savings,
            "volume_utilization": utilization,
            "weight_utilization": round(weight_ratio, 1),
            "fragile_warning": has_fragile,
        }
