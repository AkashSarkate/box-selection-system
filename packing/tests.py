import json

from django.test import Client, TestCase
from django.urls import reverse

from packing.models import Box, Order, OrderItem, Product
from packing.services.ai_assistant import AIRecommendationAssistant
from packing.services.packing_engine import ItemToPack, PackingEngine


class PackingEngineTestCase(TestCase):
    def setUp(self):
        self.box_small = Box.objects.create(
            name="Small Box", code="BOX-S", length=20.0, width=15.0, height=10.0, max_weight=3.0, cost=1.00
        )
        self.box_medium = Box.objects.create(
            name="Medium Box", code="BOX-M", length=30.0, width=20.0, height=15.0, max_weight=8.0, cost=2.00
        )
        self.box_large = Box.objects.create(
            name="Large Box", code="BOX-L", length=50.0, width=40.0, height=30.0, max_weight=20.0, cost=4.50
        )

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

    def test_get_orientations_counts(self):
        self.assertEqual(len(PackingEngine.get_orientations(10, 20, 30)), 6)
        self.assertEqual(len(PackingEngine.get_orientations(10, 10, 20)), 3)
        self.assertEqual(len(PackingEngine.get_orientations(10, 10, 10)), 1)

    def test_fits_single_item_with_rotation(self):
        tall_item = ItemToPack(
            product_id=1, name="Rod", sku="ROD-1", length=3.0, width=3.0, height=18.0, weight=0.2, is_fragile=False
        )
        self.assertTrue(PackingEngine.fits_single_item(tall_item, self.box_small))

        too_long = ItemToPack(
            product_id=2, name="Beam", sku="BEAM-1", length=25.0, width=3.0, height=3.0, weight=0.2, is_fragile=False
        )
        self.assertFalse(PackingEngine.fits_single_item(too_long, self.box_small))

    def test_single_item_optimal_selection(self):
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_small, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-S")
        self.assertEqual(float(res["selected_box"].cost), 1.00)

    def test_3d_spatial_rotation(self):
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_rotated, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-M")

    def test_weight_capacity_violation(self):
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_heavy, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, "BOX-M")

    def test_cost_minimization(self):
        res = PackingEngine.recommend_box_for_items([
            {"product": self.prod_small, "quantity": 2},
            {"product": self.prod_rotated, "quantity": 1},
        ])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(float(res["selected_box"].cost), 2.00)

    def test_tie_break_prefers_higher_utilization(self):
        tight_box = Box.objects.create(
            name="Compact Same-Price Box", code="BOX-COMP", length=16.0, width=11.0, height=4.0, max_weight=3.0, cost=1.00
        )
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_small, "quantity": 1}])
        self.assertIsNotNone(res["selected_box"])
        self.assertEqual(res["selected_box"].code, tight_box.code)

    def test_inactive_box_is_ignored(self):
        Box.objects.create(
            name="Cheap Inactive Box", code="BOX-OFF", length=20.0, width=15.0, height=10.0, max_weight=5.0, cost=0.10, is_active=False
        )
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_small, "quantity": 1}])
        self.assertEqual(res["selected_box"].code, "BOX-S")

    def test_fragile_buffering_rejects_tight_fit(self):
        # Small box volume = 3000 cm³. Item volume = 2800 cm³; buffered (1.10x) = 3080 cm³ > 3000 cm³.
        fragile_tight = Product.objects.create(
            name="Glass Frame", sku="PROD-GLASS", length=20.0, width=14.0, height=10.0, weight=1.0, is_fragile=True
        )
        res = PackingEngine.recommend_box_for_items([{"product": fragile_tight, "quantity": 1}])
        self.assertTrue(res["has_fragile"])
        self.assertEqual(res["buffer_ratio"], 1.10)
        self.assertEqual(res["selected_box"].code, "BOX-M")

    def test_shelf_packing_multi_item_fit_and_overflow(self):
        item = ItemToPack(
            product_id=1, name="Block", sku="BLK", length=10.0, width=10.0, height=5.0, weight=0.5, is_fragile=False
        )
        # 4 blocks fit inside 20x15x10 (two stacked layers of 2), 9 blocks exceed 3000 cm³.
        self.assertTrue(PackingEngine.fit_3d_shelf_packing([item] * 4, self.box_small))
        self.assertFalse(PackingEngine.fit_3d_shelf_packing([item] * 9, self.box_small))

    def test_empty_items_returns_error(self):
        res = PackingEngine.recommend_box_for_items([])
        self.assertIsNone(res["selected_box"])
        self.assertIn("error", res)

    def test_no_suitable_box_fits(self):
        res = PackingEngine.recommend_box_for_items([{"product": self.prod_huge, "quantity": 1}])
        self.assertIsNone(res["selected_box"])
        self.assertGreater(len(res["rejected_boxes"]), 0)

    def test_assistant_insights_fragile_and_no_fit(self):
        fit_res = PackingEngine.recommend_box_for_items([{"product": self.prod_fragile, "quantity": 1}])
        insights = AIRecommendationAssistant.generate_insights(fit_res)
        self.assertTrue(insights["fragile_warning"])
        self.assertEqual(fit_res["selected_box"].code, "BOX-S")
        self.assertEqual(insights["cost_savings"], 1.00)  # Medium $2.00 - Small $1.00
        self.assertTrue(any("FRAGILE" in line for line in insights["packing_instructions"]))

        no_fit_res = PackingEngine.recommend_box_for_items([{"product": self.prod_huge, "quantity": 1}])
        no_fit_insights = AIRecommendationAssistant.generate_insights(no_fit_res)
        self.assertEqual(no_fit_insights["efficiency_score"], 0)
        self.assertEqual(no_fit_insights["cost_savings"], 0.0)


class APIAndViewsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.box = Box.objects.create(
            name="Standard Box", code="BOX-STD", length=30.0, width=20.0, height=10.0, max_weight=5.0, cost=1.50
        )
        self.prod = Product.objects.create(
            name="Widget", sku="WIDGET-01", length=10.0, width=10.0, height=5.0, weight=0.5, is_fragile=False
        )
        self.order = Order.objects.create(order_number="ORD-9001", customer_name="Test Buyer")
        OrderItem.objects.create(order=self.order, product=self.prod, quantity=2)

    def test_recommend_box_api_get_rejected(self):
        response = self.client.get(reverse("api_recommend_box"))
        self.assertEqual(response.status_code, 405)

    def test_recommend_box_api_invalid_json(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data="{not-json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_recommend_box_api_missing_payload_keys(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"unexpected": []}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_recommend_box_api_empty_items(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"items": []}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_recommend_box_api_success(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"items": [{"product_id": self.prod.id, "quantity": 2}]}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["selected_box"]["code"], "BOX-STD")
        self.assertIn("ai_insights", data)

    def test_recommend_box_api_by_order_id(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"order_id": self.order.id}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["selected_box"]["code"], "BOX-STD")

    def test_recommend_box_api_invalid_order_id(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"order_id": 999999}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_recommend_box_api_custom_items(self):
        payload = {
            "custom_items": [
                {"name": "Custom Toy", "length": 12, "width": 8, "height": 5, "weight": 0.4, "is_fragile": True}
            ]
        }
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "success")

    def test_recommend_box_api_invalid_product(self):
        response = self.client.post(
            reverse("api_recommend_box"),
            data=json.dumps({"items": [{"product_id": 999999, "quantity": 1}]}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 404)

    def test_html_views_render(self):
        for route in [
            reverse("dashboard"),
            reverse("product_list"),
            reverse("box_list"),
            reverse("order_create"),
            reverse("order_detail", args=[self.order.id]),
        ]:
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200, msg=f"Failed route: {route}")
