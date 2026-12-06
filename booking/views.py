"""ویوهای سامانه نوبت‌دهی پزشک (Sprint 1)."""

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import IntegrityError
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import DoctorSearchForm, EmailAuthenticationForm, RegisterForm
from .models import Appointment, DoctorProfile, Specialty, TimeSlot, User
from .persian_utils import jdatetime_long
from .services import SlotUnavailable, build_slots_for_doctor, cancel_appointment, reserve_slot


def home(request):
    """صفحه اصلی: معرفی کوتاه سامانه و شمار وضعیت سامانه."""
    stats = {
        "doctors": DoctorProfile.objects.count(),
        "specialties": Specialty.objects.count(),
        "free_slots": TimeSlot.objects.filter(
            is_booked=False, start_at__gt=timezone.now()
        ).count(),
    }
    return render(request, "booking/home.html", {"stats": stats})


def register(request):
    """ثبت‌نام بیمار یا پزشک."""
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        profile = getattr(form, "created_doctor_profile", None)
        if profile is not None:
            created = build_slots_for_doctor(profile)
            messages.success(
                request,
                f"حساب پزشک ساخته شد و {created} بازه زمانی آزاد برای شما ثبت شد. "
                "اکنون می‌توانید وارد شوید.",
            )
        else:
            messages.success(
                request, "ثبت‌نام شما با موفقیت انجام شد. اکنون وارد شوید."
            )
        return redirect("login")
    return render(request, "booking/register.html", {"form": form})


class BookingLoginView(LoginView):
    """ورود به سامانه با ایمیل یا نام کاربری."""

    template_name = "registration/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        messages.success(
            self.request, f"خوش آمدید، {self.request.user} عزیز."
        )
        return str(reverse_lazy("doctors"))


def logout_view(request):
    auth_logout(request)
    messages.success(request, "از حساب خود خارج شدید.")
    return redirect("home")


def doctor_list(request):
    """فهرست پزشکان همراه با جست‌وجو و فیلتر تخصص."""
    form = DoctorSearchForm(request.GET or None)
    doctors = DoctorProfile.objects.select_related("user", "specialty").annotate(
        free_count=Count(
            "slots",
            filter=Q(slots__is_booked=False, slots__start_at__gt=timezone.now()),
        )
    )
    if form.is_valid():
        query = form.cleaned_data.get("q")
        specialty = form.cleaned_data.get("specialty")
        if query:
            doctors = doctors.filter(
                Q(user__full_name__icontains=query)
                | Q(user__username__icontains=query)
                | Q(specialty__title__icontains=query)
            )
        if specialty:
            doctors = doctors.filter(specialty=specialty)
    return render(
        request,
        "booking/doctors.html",
        {"doctors": doctors, "form": form, "specialties": Specialty.objects.all()},
    )


def doctor_detail(request, pk):
    """پروفایل پزشک و بازه‌های زمانی آزاد او."""
    doctor = get_object_or_404(
        DoctorProfile.objects.select_related("user", "specialty"), pk=pk
    )
    free_slots = (
        TimeSlot.objects.filter(
            doctor=doctor, is_booked=False, start_at__gt=timezone.now()
        )
        .order_by("start_at")[:24]
    )
    my_active_slot_ids = set()
    if request.user.is_authenticated and request.user.is_patient:
        my_active_slot_ids = set(
            Appointment.objects.filter(
                patient=request.user, status=Appointment.Status.CONFIRMED
            ).values_list("slot_id", flat=True)
        )
    return render(
        request,
        "booking/doctor_detail.html",
        {
            "doctor": doctor,
            "slots": free_slots,
            "my_active_slot_ids": my_active_slot_ids,
        },
    )


@require_POST
@login_required
def book_slot(request, slot_id):
    """رزرو یک بازه زمانی؛ فقط بیمار و فقط با ورود به حساب."""
    if not request.user.is_patient:
        messages.error(request, "رزرو نوبت تنها با حساب بیمار امکان‌پذیر است.")
        return redirect("home")
    slot = get_object_or_404(TimeSlot.objects.select_related("doctor"), pk=slot_id)
    try:
        appointment = reserve_slot(slot_id, request.user)
    except SlotUnavailable as error:
        messages.error(request, str(error))
        return redirect("doctor_detail", pk=slot.doctor_id)
    except IntegrityError:
        messages.error(
            request, "این بازه هم‌اکنون توسط بیمار دیگری رزرو شده است."
        )
        return redirect("doctor_detail", pk=slot.doctor_id)
    messages.success(
        request,
        "نوبت شما با {doctor} در {when} ثبت شد.".format(
            doctor=f"دکتر {appointment.doctor.user.full_name}",
            when=jdatetime_long(appointment.slot.start_at),
        ),
    )
    return redirect("my_appointments")


@login_required
def my_appointments(request):
    """نوبت‌های بیمار: زمان‌بندی‌شده و گذشته."""
    if not request.user.is_patient:
        messages.info(request, "این صفحه برای حساب بیماران است.")
        return redirect("home")
    base = (
        Appointment.objects.filter(patient=request.user)
        .select_related("doctor__user", "doctor__specialty", "slot")
        .order_by("slot__start_at")
    )
    now = timezone.now()
    upcoming = base.filter(status=Appointment.Status.CONFIRMED, slot__start_at__gt=now)
    past = base.exclude(pk__in=[a.pk for a in upcoming])
    return render(
        request,
        "booking/my_appointments.html",
        {"upcoming": upcoming, "past": past},
    )


@require_POST
@login_required
def cancel_my_appointment(request, pk):
    """لغو نوبت آینده توسط بیمار؛ بازه زمانی آزاد می‌شود."""
    appointment = get_object_or_404(Appointment, pk=pk, patient=request.user)
    try:
        cancel_appointment(appointment)
    except SlotUnavailable as error:
        messages.error(request, str(error))
    else:
        messages.success(request, "نوبت شما لغو شد و بازه زمانی آزاد گردید.")
    return redirect("my_appointments")
