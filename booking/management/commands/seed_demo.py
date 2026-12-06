"""داده‌های نمونه برای نمایش و آزمایش سامانه.

اجرا:  python manage.py seed_demo
"""

from django.core.management.base import BaseCommand

from booking.models import Appointment, DoctorProfile, Specialty, TimeSlot, User
from booking.services import build_slots_for_doctor

SPECIALTIES = [
    "پزشکی عمومی",
    "قلب و عروق",
    "اطفال",
    "پوست و مو",
    "ارتوپدی",
    "زنان و زایمان",
    "چشم‌پزشکی",
]

DOCTORS = [
    ("سارا محمدی", "sara.mohammadi@example.com", "قلب و عروق", "۱۱۱۲۲", 450000),
    ("رضا کاظمی", "reza.kazemi@example.com", "پزشکی عمومی", "۱۱۳۴۴", 200000),
    ("مریم توکلی", "maryam.tavakoli@example.com", "اطفال", "۱۱۵۶۶", 250000),
    ("علی نیک‌پور", "ali.nikpour@example.com", "پوست و مو", "۱۱۷۸۸", 300000),
    ("فاطمه رستمی", "fatemeh.rostami@example.com", "ارتوپدی", "۱۱۹۹۰", 350000),
]

PATIENTS = [
    ("نیما شریفی", "nima.sharifi@example.com", "09121234567"),
    ("زهرا احمدی", "zahra@example.com", "09351234567"),
]


class Command(BaseCommand):
    help = "ساخت تخصص‌ها، پزشکان، بیماران نمونه و بازه‌های زمانی آزاد"

    def handle(self, *args, **options):
        specialties = {}
        for title in SPECIALTIES:
            specialty, _ = Specialty.objects.get_or_create(title=title)
            specialties[title] = specialty

        for full_name, email, specialty_title, license_number, fee in DOCTORS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": email.split("@")[0],
                    "full_name": full_name,
                    "role": User.Role.DOCTOR,
                },
            )
            if created:
                user.set_password("Doctor@1234")
                user.save()
            profile, _ = DoctorProfile.objects.get_or_create(
                user=user,
                defaults={
                    "specialty": specialties[specialty_title],
                    "license_number": license_number,
                    "visit_fee": fee,
                    "bio": f"دکتر {full_name}، متخصص {specialty_title} با سابقه ویزیت سرپایی.",
                },
            )
            created_slots = build_slots_for_doctor(profile)
            self.stdout.write(
                self.style.SUCCESS(
                    f"پزشک {full_name}: {created_slots} بازه زمانی جدید ساخته شد."
                )
            )

        for full_name, email, phone in PATIENTS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": email.split("@")[0],
                    "full_name": full_name,
                    "role": User.Role.PATIENT,
                    "phone": phone,
                },
            )
            if created:
                user.set_password("Patient@1234")
                user.save()
            self.stdout.write(self.style.SUCCESS(f"بیمار نمونه: {full_name}"))

        if not User.objects.filter(username="admin").exists():
            admin = User.objects.create_superuser(
                username="admin",
                email="admin@example.com",
                password="Admin@12345",
                full_name="مدیر سامانه",
                role=User.Role.PATIENT,
            )
            admin.save()
            self.stdout.write(self.style.SUCCESS("حساب مدیر سامانه ساخته شد."))

        self.stdout.write(
            self.style.SUCCESS(
                f"پایان: {Specialty.objects.count()} تخصص، "
                f"{DoctorProfile.objects.count()} پزشک، "
                f"{TimeSlot.objects.count()} بازه زمانی، "
                f"{Appointment.objects.count()} نوبت ثبت‌شده."
            )
        )
