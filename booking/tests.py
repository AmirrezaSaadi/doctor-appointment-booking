"""آزمون‌های خودکار Sprint 1 — سامانه نوبت‌دهی پزشک."""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Appointment, DoctorProfile, Specialty, TimeSlot, User
from .services import build_slots_for_doctor

PASSWORD = "Passw0rd!123"


class BookingTestBase(TestCase):
    """داده‌های مشترک آزمون‌ها."""

    def setUp(self):
        self.cardiology = Specialty.objects.create(title="قلب و عروق")
        self.pediatrics = Specialty.objects.create(title="اطفال")

        self.doctor_user = User.objects.create_user(
            username="sara",
            email="sara@example.com",
            password=PASSWORD,
            full_name="دکتر سارا محمدی",
            role=User.Role.DOCTOR,
        )
        self.doctor = DoctorProfile.objects.create(
            user=self.doctor_user, specialty=self.cardiology, visit_fee=400000
        )
        self.other_doctor_user = User.objects.create_user(
            username="maryam",
            email="maryam@example.com",
            password=PASSWORD,
            full_name="دکتر مریم توکلی",
            role=User.Role.DOCTOR,
        )
        self.other_doctor = DoctorProfile.objects.create(
            user=self.other_doctor_user, specialty=self.pediatrics
        )
        self.patient = User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=PASSWORD,
            full_name="علی رضایی",
            role=User.Role.PATIENT,
        )
        self.other_patient = User.objects.create_user(
            username="zahra",
            email="zahra@example.com",
            password=PASSWORD,
            full_name="زهرا احمدی",
            role=User.Role.PATIENT,
        )
        self.slot = TimeSlot.objects.create(
            doctor=self.doctor,
            start_at=timezone.now() + timedelta(days=1),
            end_at=timezone.now() + timedelta(days=1, minutes=30),
        )
        self.past_slot = TimeSlot.objects.create(
            doctor=self.doctor,
            start_at=timezone.now() - timedelta(days=1),
            end_at=timezone.now() - timedelta(days=1) + timedelta(minutes=30),
        )


class RegistrationTests(BookingTestBase):
    def test_patient_registration_creates_user_with_hashed_password(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "امیررضا سعدی",
                "email": "amirreza@example.com",
                "phone": "09121234567",
                "role": User.Role.PATIENT,
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="amirreza@example.com")
        self.assertEqual(user.role, User.Role.PATIENT)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertNotEqual(user.password, PASSWORD)

    def test_doctor_registration_creates_profile_and_free_slots(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "دکتر رضا کاظمی",
                "email": "reza@example.com",
                "phone": "",
                "role": User.Role.DOCTOR,
                "specialty": self.pediatrics.pk,
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="reza@example.com")
        self.assertTrue(hasattr(user, "doctor_profile"))
        self.assertEqual(user.doctor_profile.specialty, self.pediatrics)
        self.assertGreater(TimeSlot.objects.filter(doctor=user.doctor_profile).count(), 0)

    def test_doctor_registration_without_specialty_is_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "دکتر بی‌تخصص",
                "email": "nospecialty@example.com",
                "role": User.Role.DOCTOR,
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="nospecialty@example.com").exists())
        self.assertContains(response, "انتخاب تخصص الزامی است")

    def test_duplicate_email_is_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "کاربر تکراری",
                "email": "sara@example.com",
                "role": User.Role.PATIENT,
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertContains(response, "قبلاً در سامانه ثبت شده است")
        self.assertEqual(User.objects.filter(email="sara@example.com").count(), 1)

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "کاربر آزمایشی",
                "email": "mismatch@example.com",
                "role": User.Role.PATIENT,
                "password1": PASSWORD,
                "password2": "SomethingElse!123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="mismatch@example.com").exists())

    def test_short_password_is_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "کاربر آزمایشی",
                "email": "shortpass@example.com",
                "role": User.Role.PATIENT,
                "password1": "123",
                "password2": "123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email="shortpass@example.com").exists())

    def test_invalid_phone_number_is_rejected(self):
        response = self.client.post(
            reverse("register"),
            {
                "full_name": "کاربر آزمایشی",
                "email": "badphone@example.com",
                "phone": "12345",
                "role": User.Role.PATIENT,
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertContains(response, "۱۱ رقم و با ۰۹")
        self.assertFalse(User.objects.filter(email="badphone@example.com").exists())


class LoginTests(BookingTestBase):
    def test_login_with_email_works(self):
        response = self.client.post(
            reverse("login"), {"username": "ali@example.com", "password": PASSWORD}, follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["user"].is_authenticated)

    def test_login_with_wrong_password_shows_persian_error(self):
        response = self.client.post(
            reverse("login"), {"username": "ali@example.com", "password": "wrong-pass"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "رمز عبور اشتباه است")
        self.assertFalse(response.context["user"].is_authenticated)


class DoctorListTests(BookingTestBase):
    def test_doctor_list_shows_doctors_with_free_slot_count(self):
        response = self.client.get(reverse("doctors"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "دکتر سارا محمدی")
        self.assertNotContains(response, "علی رضایی")

    def test_search_by_name_and_specialty_filter(self):
        response = self.client.get(reverse("doctors"), {"q": "مریم"})
        self.assertContains(response, "دکتر مریم توکلی")
        self.assertNotContains(response, "دکتر سارا محمدی")

        response = self.client.get(
            reverse("doctors"), {"specialty": self.cardiology.pk}
        )
        self.assertContains(response, "دکتر سارا محمدی")
        self.assertNotContains(response, "دکتر مریم توکلی")

    def test_doctor_detail_lists_free_slots_only(self):
        TimeSlot.objects.create(
            doctor=self.doctor,
            start_at=timezone.now() + timedelta(days=2),
            end_at=timezone.now() + timedelta(days=2, minutes=30),
            is_booked=True,
        )
        response = self.client.get(reverse("doctor_detail", args=[self.doctor.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["slots"]), 1)
        self.assertContains(response, "رزرو")


class BookingTests(BookingTestBase):
    def test_booking_requires_login(self):
        response = self.client.post(reverse("book_slot", args=[self.slot.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Appointment.objects.exists())

    def test_doctor_cannot_book_appointment(self):
        self.client.force_login(self.doctor_user)
        response = self.client.post(
            reverse("book_slot", args=[self.slot.pk]), follow=True
        )
        self.assertContains(response, "تنها با حساب بیمار")
        self.assertFalse(Appointment.objects.exists())

    def test_patient_can_book_free_slot(self):
        self.client.force_login(self.patient)
        response = self.client.post(
            reverse("book_slot", args=[self.slot.pk]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.is_booked)
        appointment = Appointment.objects.get()
        self.assertEqual(appointment.patient, self.patient)
        self.assertEqual(appointment.status, Appointment.Status.CONFIRMED)
        self.assertContains(response, "ثبت شد")

    def test_second_booking_of_same_slot_is_rejected(self):
        self.client.force_login(self.patient)
        self.client.post(reverse("book_slot", args=[self.slot.pk]))
        self.client.force_login(self.other_patient)
        response = self.client.post(
            reverse("book_slot", args=[self.slot.pk]), follow=True
        )
        self.assertContains(response, "رزرو شده است")
        self.assertEqual(Appointment.objects.count(), 1)

    def test_database_constraint_prevents_double_booking(self):
        self.client.force_login(self.patient)
        self.client.post(reverse("book_slot", args=[self.slot.pk]))
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Appointment.objects.create(
                    slot=self.slot, patient=self.other_patient, doctor=self.doctor
                )
        self.assertEqual(Appointment.objects.count(), 1)

    def test_booking_past_slot_is_rejected(self):
        self.client.force_login(self.patient)
        response = self.client.post(
            reverse("book_slot", args=[self.past_slot.pk]), follow=True
        )
        self.assertContains(response, "گذشته است")
        self.assertFalse(Appointment.objects.exists())


class CancelAppointmentTests(BookingTestBase):
    def setUp(self):
        super().setUp()
        self.appointment = Appointment.objects.create(
            slot=self.slot, patient=self.patient, doctor=self.doctor
        )
        self.slot.is_booked = True
        self.slot.save()

    def test_patient_can_cancel_upcoming_appointment_and_slot_is_freed(self):
        self.client.force_login(self.patient)
        response = self.client.post(
            reverse("cancel_appointment", args=[self.appointment.pk]), follow=True
        )
        self.appointment.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CANCELLED)
        self.assertFalse(self.slot.is_booked)
        self.assertContains(response, "لغو شد")

    def test_another_patient_cannot_cancel_someone_else_appointment(self):
        self.client.force_login(self.other_patient)
        response = self.client.post(
            reverse("cancel_appointment", args=[self.appointment.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, Appointment.Status.CONFIRMED)

    def test_past_appointment_cannot_be_cancelled(self):
        past_appointment = Appointment.objects.create(
            slot=self.past_slot, patient=self.patient, doctor=self.doctor
        )
        self.client.force_login(self.patient)
        response = self.client.post(
            reverse("cancel_appointment", args=[past_appointment.pk]), follow=True
        )
        past_appointment.refresh_from_db()
        self.assertEqual(past_appointment.status, Appointment.Status.CONFIRMED)
        self.assertContains(response, "قابل لغو نیستند")


class PageTests(BookingTestBase):
    def test_home_page_renders(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "سامانه نوبت‌دهی پزشک")

    def test_my_appointments_requires_login(self):
        response = self.client.get(reverse("my_appointments"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_my_appointments_lists_only_own_bookings(self):
        Appointment.objects.create(
            slot=self.slot, patient=self.other_patient, doctor=self.doctor
        )
        other_slot = TimeSlot.objects.create(
            doctor=self.other_doctor,
            start_at=timezone.now() + timedelta(days=3),
            end_at=timezone.now() + timedelta(days=3, minutes=30),
        )
        Appointment.objects.create(
            slot=other_slot, patient=self.patient, doctor=self.other_doctor
        )
        self.client.force_login(self.patient)
        response = self.client.get(reverse("my_appointments"))
        self.assertContains(response, "دکتر مریم توکلی")
        self.assertNotContains(response, "دکتر سارا محمدی")


class SlotServiceTests(BookingTestBase):
    def test_build_slots_is_idempotent(self):
        before = TimeSlot.objects.filter(doctor=self.doctor).count()
        first = build_slots_for_doctor(self.doctor, days=3)
        second = build_slots_for_doctor(self.doctor, days=3)
        self.assertGreater(first, 0)
        self.assertEqual(second, 0)
        self.assertEqual(
            TimeSlot.objects.filter(doctor=self.doctor).count(), before + first
        )

    def test_slot_conflict_check_marks_only_requested_slot(self):
        second_slot = TimeSlot.objects.create(
            doctor=self.doctor,
            start_at=timezone.now() + timedelta(days=4),
            end_at=timezone.now() + timedelta(days=4, minutes=30),
        )
        self.client.force_login(self.patient)
        self.client.post(reverse("book_slot", args=[self.slot.pk]))
        second_slot.refresh_from_db()
        self.slot.refresh_from_db()
        self.assertTrue(self.slot.is_booked)
        self.assertFalse(second_slot.is_booked)
