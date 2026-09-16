import json
from django.test import TestCase, Client
from django.urls import reverse
from packing.models import Product, Box, Order, OrderItem, PackingRecommendation
from packing.services.packing_engine import PackingEngine
from packing.services.ai_assistant import AIRecommendationAssistant


class PackingEngineTestCase(TestCase):
    def setUp(self):
        # Create standard boxes
        self.box_small = Box.objects.create(
            name="Small Box", code="BOX-S", length=20.0, width=15.0, height=10.0, max_weight=3.0, cost=1.00
        )
        self.box_medium = Box.objects.create(
            name="Medium Box", code="BOX-M", length=30.0, width=20.0, height=15.0, max_weight=8.0, cost=2.00
        )
        self.box_large = Box.objects.create(
            name="Large Box", code="BOX-L", length=50.0, width=40.0, height=30.0, max_weight=20.0, cost=4.50
        )

        # Create products
        self.prod_small = Product.objects.create(
            name="Book", sku="PROD-BOOK", length=15.0, width=10.0, height=3.0, weight=0.5, is_fragile=False
        )
        self.prod_rotated = Product.objects.create(
            name="Poster Tube", sku="PROD-TUBE", length=28.0, width=8.0, height=8.0, weight=0.6, is_fragile=False
        )
        self.prod_heavy = Product.objects.create(
            name="Dumbbell", sku="PROD-HEAVY", length=15.0, width=10.0, height=10.0, weight=6.0, is_fragile=False
        )
        self.prod_fragile = Product.objects.create(
            name="Vase", sku="PROD-VASE", length=18.0, width=12.0, height=8.0, weight=1.2, is_fragile=True
        )
        self.prod_huge = Product.objects.create(
            name="TV Stand", sku="PROD-HUGE", length=100.0, width=80.0, height=50.0, weight=40.0, is_fragile=False
        )

    def test_single_item_optimal_selection(self):
        """Test that small item picks the small box ($1.00) instead of larger/costlier boxes."""
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_small, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-S")
        self.assertEqual(float(res["selected_box"].cost), 1.00)

    def test_3d_spatial_rotation(self):
        """
        Poster tube length=28cm exceeds small box length=20cm,
        but fits in medium box length=30cm.
        """
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_rotated, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-M")

    def test_weight_capacity_violation(self):
        """
        Dumbbell (6kg) fits small box volume, but violates small box max_weight (3kg).
        Must pick medium box (max weight 8kg).
        """
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_heavy, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-M")

    def test_cost_minimization(self):
        """
        When both Medium Box ($2.00) and Large Box ($4.50) fit the items,
        engine must select Medium Box ($2.00).
        """
        res = PackingEngine.recommend_box_for_items([
            {"product": self.prod_small, "quantity": 2},
            {"product": self.prod_rotated, "quantity": 1}
        ])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(float(res["selected_box"].cost), 2.00)

    def test_fragile_buffering(self):
        """Test that fragile products trigger buffer_ratio=1.10."""
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_fragile, "quantity": 1}])
        self.assertTrue(res["has_fragile"])
        self.assertEqual(res["buffer_ratio"], 1.10)

    def test_no_suitable_box_fits(self):
        """Huge item exceeding all inventory boxes returns None."""
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_huge, "quantity": 1}])
        self.assertIsNone(res["selected_box"])
        self.assertGreater(len(res["rejected_boxes"]), 0)


class APIEndpointTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.box = Box.objects.create(
            name="Standard Box", code="BOX-STD", length=30.0, width=20.0, height=10.0, max_weight=5.0, cost=1.50
        )
        self.prod = Product.objects.create(
            name="Widget", sku="WIDGET-01", length=10.0, width=10.0, height=5.0, weight=0.5, is_fragile=False
        )

    def test_recommend_box_api_success(self):
        payload = {
            "items": [
                {"product_id": self.prod.id, "quantity": 2}
            ]
        }
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["selected_box"]["code"], "BOX-STD")
        self.assertIn("ai_insights", data)

    def test_recommend_box_api_custom_items(self):
        payload = {
            "custom_items": [
                {"name": "Custom Toy", "length": 12, "width": 8, "height": 5, "weight": 0.4, "is_fragile": True}
            ]
        }
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")

    def test_recommend_box_api_invalid_product(self):
        payload = {"items": [{"product_id": 999999, "quantity": 1}]}
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps(payload),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 404)
