import json
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages

from packing.models import Product, Box, Order, OrderItem, PackingRecommendation
from packing.services.packing_engine import PackingEngine
from packing.services.ai_assistant import AIRecommendationAssistant


def dashboard_view(request: HttpRequest) -> HttpResponse:
    """Render the main interactive dashboard."""
    products = Product.objects.all()
    boxes = Box.objects.filter(is_active=True).order_by("cost")
    recent_orders = Order.objects.prefetch_related("items__product").order_by("-created_at")[:10]
    recent_recommendations = PackingRecommendation.objects.select_related("selected_box", "order").order_by("-created_at")[:5]

    context = {
        "products": products,
        "boxes": boxes,
        "recent_orders": recent_orders,
        "recent_recommendations": recent_recommendations,
    }
    return render(request, "packing/dashboard.html", context)


@csrf_exempt
def recommend_box_api(request: HttpRequest) -> JsonResponse:
    """
    POST API Endpoint: `/api/recommend-box/`
    Payload sample:
    {
        "items": [
            {"product_id": 1, "quantity": 2},
            {"product_id": 2, "quantity": 1}
        ],
        "order_id": 10 (optional)
    }
    OR custom product payload:
    {
        "custom_items": [
            {"name": "Custom Product", "length": 25, "width": 15, "height": 10, "weight": 3.0, "is_fragile": true}
        ]
    }
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST method required"}, status=405)

    try:
        data = json.loads(request.body.decode("utf-8")) if request.body else request.POST
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON format"}, status=400)

    item_entries = []
    order_obj = None

    order_id = data.get("order_id")
    if order_id:
        try:
            order_obj = Order.objects.get(id=order_id)
            for item in order_obj.items.all():
                item_entries.append({"product": item.product, "quantity": item.quantity})
        except Order.DoesNotExist:
            return JsonResponse({"error": f"Order #{order_id} not found"}, status=404)
    elif "items" in data:
        items_payload = data.get("items", [])
        for entry in items_payload:
            prod_id = entry.get("product_id")
            qty = entry.get("quantity", 1)
            try:
                prod = Product.objects.get(id=prod_id)
                item_entries.append({"product": prod, "quantity": qty})
            except Product.DoesNotExist:
                return JsonResponse({"error": f"Product ID {prod_id} not found"}, status=404)
    elif "custom_items" in data:
        custom_payload = data.get("custom_items", [])
        for idx, entry in enumerate(custom_payload):
            prod = Product(
                id=9999 + idx,
                name=entry.get("name", f"Custom Item {idx+1}"),
                sku=f"CUSTOM-{idx+1}",
                length=float(entry.get("length", 10.0)),
                width=float(entry.get("width", 10.0)),
                height=float(entry.get("height", 10.0)),
                weight=float(entry.get("weight", 1.0)),
                is_fragile=bool(entry.get("is_fragile", False)),
            )
            item_entries.append({"product": prod, "quantity": entry.get("quantity", 1)})
    else:
        return JsonResponse({"error": "Payload must include 'items', 'order_id', or 'custom_items'"}, status=400)

    if not item_entries:
        return JsonResponse({"error": "No items provided for calculation"}, status=400)

    # Run packing engine logic
    rec_result = PackingEngine.recommend_box_for_items(item_entries)
    ai_insights = AIRecommendationAssistant.generate_insights(rec_result)

    selected_box = rec_result.get("selected_box")

    # Save to recommendation audit log
    recommendation_log = PackingRecommendation.objects.create(
        order=order_obj,
        selected_box=selected_box,
        is_fit_found=selected_box is not None,
        total_weight=rec_result.get("total_weight", 0.0),
        total_volume=rec_result.get("total_volume", 0.0),
        volume_utilization=ai_insights.get("volume_utilization", 0.0),
        ai_explanation=json.dumps(ai_insights),
    )

    response_data = {
        "status": "success",
        "recommendation_id": recommendation_log.id,
        "selected_box": {
            "id": selected_box.id,
            "name": selected_box.name,
            "code": selected_box.code,
            "cost": float(selected_box.cost),
            "dimensions": f"{selected_box.length}x{selected_box.width}x{selected_box.height} cm",
            "max_weight": selected_box.max_weight,
        } if selected_box else None,
        "total_weight_kg": rec_result.get("total_weight"),
        "total_volume_cm3": rec_result.get("total_volume"),
        "has_fragile_items": rec_result.get("has_fragile"),
        "ai_insights": ai_insights,
        "valid_boxes_count": len(rec_result.get("valid_boxes", [])),
        "valid_boxes": [
            {
                "id": v["box"].id,
                "name": v["box"].name,
                "code": v["box"].code,
                "cost": v["cost"],
                "utilization_pct": v["utilization"],
                "dimensions": f"{v['box'].length}x{v['box'].width}x{v['box'].height} cm",
            }
            for v in rec_result.get("valid_boxes", [])
        ],
        "rejected_boxes": [
            {
                "id": r["box"].id,
                "name": r["box"].name,
                "code": r["box"].code,
                "reasons": r["reasons"],
            }
            for r in rec_result.get("rejected_boxes", [])
        ],
    }

    return JsonResponse(response_data)


def product_list_view(request: HttpRequest) -> HttpResponse:
    """View & Manage Products."""
    if request.method == "POST":
        name = request.POST.get("name")
        sku = request.POST.get("sku")
        length = float(request.POST.get("length", 0))
        width = float(request.POST.get("width", 0))
        height = float(request.POST.get("height", 0))
        weight = float(request.POST.get("weight", 0))
        is_fragile = request.POST.get("is_fragile") == "on"

        Product.objects.create(
            name=name, sku=sku, length=length, width=width, height=height, weight=weight, is_fragile=is_fragile
        )
        messages.success(request, f"Product '{name}' created successfully!")
        return redirect("product_list")

    products = Product.objects.all().order_by("-created_at")
    return render(request, "packing/products.html", {"products": products})


def box_list_view(request: HttpRequest) -> HttpResponse:
    """View & Manage Box Inventory."""
    if request.method == "POST":
        name = request.POST.get("name")
        code = request.POST.get("code")
        length = float(request.POST.get("length", 0))
        width = float(request.POST.get("width", 0))
        height = float(request.POST.get("height", 0))
        max_weight = float(request.POST.get("max_weight", 0))
        cost = float(request.POST.get("cost", 0))

        Box.objects.create(
            name=name, code=code, length=length, width=width, height=height, max_weight=max_weight, cost=cost
        )
        messages.success(request, f"Box '{name}' added to inventory!")
        return redirect("box_list")

    boxes = Box.objects.all().order_by("cost")
    return render(request, "packing/boxes.html", {"boxes": boxes})


def order_create_view(request: HttpRequest) -> HttpResponse:
    """Create new order and run box selection."""
    if request.method == "POST":
        customer_name = request.POST.get("customer_name", "Guest Customer")
        order_number = f"ORD-{Order.objects.count() + 1001}"
        order = Order.objects.create(order_number=order_number, customer_name=customer_name)

        product_ids = request.POST.getlist("product_id")
        quantities = request.POST.getlist("quantity")

        for pid, qty in zip(product_ids, quantities):
            if pid and int(qty) > 0:
                prod = Product.objects.get(id=int(pid))
                OrderItem.objects.create(order=order, product=prod, quantity=int(qty))

        messages.success(request, f"Order #{order_number} created!")
        return redirect("order_detail", order_id=order.id)

    products = Product.objects.all()
    return render(request, "packing/create_order.html", {"products": products})


def order_detail_view(request: HttpRequest, order_id: int) -> HttpResponse:
    """View Order details and perform real-time recommendation."""
    order = get_object_or_404(Order, id=order_id)
    items_list = [{"product": item.product, "quantity": item.quantity} for item in order.items.all()]

    rec_result = PackingEngine.recommend_box_for_items(items_list)
    ai_insights = AIRecommendationAssistant.generate_insights(rec_result)

    context = {
        "order": order,
        "rec_result": rec_result,
        "ai_insights": ai_insights,
    }
    return render(request, "packing/order_detail.html", context)
