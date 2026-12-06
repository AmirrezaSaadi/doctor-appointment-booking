"""مسیرهای اپلیکیشن نوبت‌دهی."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("login/", views.BookingLoginView.as_view(), name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("doctors/", views.doctor_list, name="doctors"),
    path("doctors/<int:pk>/", views.doctor_detail, name="doctor_detail"),
    path("slots/<int:slot_id>/book/", views.book_slot, name="book_slot"),
    path("appointments/me/", views.my_appointments, name="my_appointments"),
    path(
        "appointments/<int:pk>/cancel/",
        views.cancel_my_appointment,
        name="cancel_appointment",
    ),
]
