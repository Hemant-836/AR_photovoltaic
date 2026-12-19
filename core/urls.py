from django.urls import path
from . import views

urlpatterns = [
    path("health", views.health, name="health"),
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("services/", views.services, name="services"),
    path("products/", views.products, name="products"),
    path("contact/", views.contact, name="contact"),
    path("calculator/", views.calculator, name="calculator"),

    path(
        "quotation/<str:reference>/pdf/",
        views.download_quotation_pdf,
        name="download_quotation_pdf",
    ),

    path("track-project/", views.track_project, name="track_project"),
    path(
        "approve-quotation/<str:reference>/",
        views.approve_quotation,
        name="approve_quotation"
    ),
]