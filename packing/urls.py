from django.urls import path
from packing import views

urlpatterns = [
    path("", views.dashboard_view, name="dashboard"),
    path("products/", views.product_list_view, name="product_list"),
    path("boxes/", views.box_list_view, name="box_list"),
    path("orders/create/", views.order_create_view, name="order_create"),
    path("orders/<int:order_id>/", views.order_detail_view, name="order_detail"),
    path("api/recommend-box/", views.recommend_box_api, name="api_recommend_box"),
]
