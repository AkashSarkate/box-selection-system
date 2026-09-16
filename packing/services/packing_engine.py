import itertools
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
from packing.models import Box, Product


@dataclass
class ItemToPack:
    product_id: int
    name: str
    sku: str
    length: float
    width: float
    height: float
    weight: float
    is_fragile: bool

    @property
    def volume(self) -> float:
        return self.length * self.width * self.height


class PackingEngine:
    """
    Algorithmic 3D Box Selection Engine.
    Evaluates 3D rotations, weight constraints, volumetric buffering, and cost optimization.
    """

    @staticmethod
    def get_orientations(l: float, w: float, h: float) -> List[Tuple[float, float, float]]:
        """Return unique 3D spatial orientations (permutations of L, W, H)."""
        dims = [l, w, h]
        orientations = set(itertools.permutations(dims))
        return list(orientations)

    @classmethod
    def fits_single_item(cls, item: ItemToPack, box: Box) -> bool:
        """Check if a single item fits in box considering all 6 3D orientations."""
        for il, iw, ih in cls.get_orientations(item.length, item.width, item.height):
            if il <= box.length and iw <= box.width and ih <= box.height:
                return True
        return False

    @classmethod
    def fit_3d_shelf_packing(cls, items: List[ItemToPack], box: Box) -> bool:
        """
        3D Shelf (First-Fit Decreasing) packing simulation heuristic.
        Packs items into layers (shelves) within the box's internal dimensions.
        """
        # Quick volume check
        total_item_vol = sum(i.volume for i in items)
        if total_item_vol > box.volume:
            return False

        # Sort items by volume descending
        sorted_items = sorted(items, key=lambda x: x.volume, reverse=True)

        box_l, box_w, box_h = box.length, box.width, box.height

        # Current shelf tracking
        curr_z = 0.0
        shelf_h = 0.0
        curr_y = 0.0
        shelf_w = 0.0
        curr_x = 0.0

        for item in sorted_items:
            packed = False
            # Try orientations for this item
            orientations = cls.get_orientations(item.length, item.width, item.height)
            # Sort orientations to prefer fitting into current shelf
            orientations.sort(key=lambda o: (o[2], o[1], o[0]))

            for il, iw, ih in orientations:
                # Check if item fits in current shelf position
                if curr_x + il <= box_l and curr_y + iw <= box_w and curr_z + ih <= box_h:
                    curr_x += il
                    shelf_w = max(shelf_w, iw)
                    shelf_h = max(shelf_h, ih)
                    packed = True
                    break

                # Try starting new row in current shelf layer
                elif il <= box_l and curr_y + shelf_w + iw <= box_w and curr_z + ih <= box_h:
                    curr_y += shelf_w
                    curr_x = il
                    shelf_w = iw
                    shelf_h = max(shelf_h, ih)
                    packed = True
                    break

                # Try starting new shelf layer
                elif il <= box_l and iw <= box_w and curr_z + shelf_h + ih <= box_h:
                    curr_z += shelf_h
                    curr_y = 0.0
                    curr_x = il
                    shelf_w = iw
                    shelf_h = ih
                    packed = True
                    break

            if not packed:
                return False

        return True

    @classmethod
    def evaluate_box_suitability(
        cls, items: List[ItemToPack], box: Box, buffer_ratio: float = 1.0
    ) -> Dict[str, Any]:
        """
        Evaluate if a box can hold the given items.
        Returns dict with status, reasons, utilization, and cost.
        """
        total_weight = sum(i.weight for i in items)
        raw_volume = sum(i.volume for i in items)
        effective_volume = raw_volume * buffer_ratio

        reasons = []
        is_fit = True

        # Check 1: Weight limit
        if total_weight > box.max_weight:
            is_fit = False
            reasons.append(f"Weight limit exceeded ({total_weight:.2f}kg > max {box.max_weight:.2f}kg)")

        # Check 2: Raw / Buffered Volume
        if effective_volume > box.volume:
            is_fit = False
            reasons.append(f"Volume limit exceeded ({effective_volume:.1f}cm³ > box {box.volume:.1f}cm³)")

        # Check 3: Individual item max dimension fit
        for item in items:
            if not cls.fits_single_item(item, box):
                is_fit = False
                reasons.append(f"Item '{item.name}' ({item.length}x{item.width}x{item.height}cm) too large for box dimensions ({box.length}x{box.width}x{box.height}cm)")

        # Check 4: 3D Multi-item shelf packing
        if is_fit and len(items) > 1:
            if not cls.fit_3d_shelf_packing(items, box):
                is_fit = False
                reasons.append("Items cannot be packed within 3D spatial box boundaries simultaneously")

        utilization = (effective_volume / box.volume * 100.0) if box.volume > 0 else 0.0

        return {
            "box": box,
            "is_fit": is_fit,
            "reasons": reasons,
            "cost": float(box.cost),
            "utilization": round(utilization, 2),
            "total_weight": round(total_weight, 2),
            "effective_volume": round(effective_volume, 2),
            "box_volume": round(box.volume, 2),
        }

    @classmethod
    def recommend_box_for_items(cls, item_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Main recommendation pipeline.
        `item_list`: List of dicts e.g. [{"product": ProductObj, "quantity": 2}, ...]
        """
        # Expand items according to quantity
        packed_items: List[ItemToPack] = []
        has_fragile = False

        for entry in item_list:
            prod: Product = entry["product"]
            qty: int = entry.get("quantity", 1)
            if prod.is_fragile:
                has_fragile = True

            for _ in range(qty):
                packed_items.append(
                    ItemToPack(
                        product_id=prod.id,
                        name=prod.name,
                        sku=prod.sku,
                        length=prod.length,
                        width=prod.width,
                        height=prod.height,
                        weight=prod.weight,
                        is_fragile=prod.is_fragile,
                    )
                )

        if not packed_items:
            return {
                "error": "No items provided for box recommendation.",
                "selected_box": None,
                "valid_boxes": [],
                "rejected_boxes": [],
            }

        # Apply 10% volumetric cushioning buffer if any fragile item present
        buffer_ratio = 1.10 if has_fragile else 1.0

        # Query all active boxes from database
        active_boxes = Box.objects.filter(is_active=True).order_by("cost", "max_weight")

        valid_candidates = []
        rejected_candidates = []

        for box in active_boxes:
            result = cls.evaluate_box_suitability(packed_items, box, buffer_ratio=buffer_ratio)
            if result["is_fit"]:
                valid_candidates.append(result)
            else:
                rejected_candidates.append(result)

        # Sort valid candidates by cost ascending, then highest volume utilization
        valid_candidates.sort(key=lambda x: (x["cost"], -x["utilization"]))

        selected_box_result = valid_candidates[0] if valid_candidates else None

        total_weight = sum(i.weight for i in packed_items)
        total_vol = sum(i.volume for i in packed_items)

        return {
            "selected_box": selected_box_result["box"] if selected_box_result else None,
            "selected_box_details": selected_box_result,
            "valid_boxes": valid_candidates,
            "rejected_boxes": rejected_candidates,
            "total_weight": round(total_weight, 2),
            "total_volume": round(total_vol, 2),
            "has_fragile": has_fragile,
            "buffer_ratio": buffer_ratio,
            "items": packed_items,
        }
