"""پنل مدیریت جنگو؛ برای مدیریت پزشکان، تخصص‌ها، بازه‌ها و نوبت‌ها."""

from django.contrib import admin

from .models import Appointment, DoctorProfile, Specialty, TimeSlot, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("username", "full_name", "email", "role", "phone", "is_staff")
    list_filter = ("role", "is_staff", "is_active")
    search_fields = ("username", "full_name", "email")


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ("title", "doctor_count")
    search_fields = ("title",)

    @admin.display(description="تعداد پزشکان")
    def doctor_count(self, obj):
        return obj.doctors.count()


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "specialty", "license_number", "visit_fee", "slot_duration")
    list_filter = ("specialty",)
    search_fields = ("user__full_name", "user__username")


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ("doctor", "start_at", "end_at", "is_booked")
    list_filter = ("is_booked", "doctor__specialty")
    list_select_related = ("doctor__user",)
    date_hierarchy = "start_at"


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "doctor", "start_at", "status", "created_at")
    list_filter = ("status", "doctor__specialty")
    search_fields = ("patient__full_name", "doctor__user__full_name")
    list_select_related = ("patient", "doctor__user", "slot")

    @admin.display(description="زمان نوبت")
    def start_at(self, obj):
        return obj.slot.start_at
