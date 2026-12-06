# Doctor Appointment Booking System — سامانه نوبت‌دهی پزشک

A Persian-first (RTL) web application where patients browse doctors, see real availability and book
appointments — while the system guarantees that one time slot can never be given to two patients.

Built with **Django + SQLite** as the Sprint 1 deliverable of a Software Engineering course project,
and kept here as a working reference implementation.

**Author:** Amirreza Saadi · [@AmirrezaSaadi](https://github.com/AmirrezaSaadi)

---

## Highlights

- **Persian RTL interface** with connected letter shaping, Persian-Indic digits and Jalali (Shamsi)
  dates everywhere — no Gregorian dates leak into the UI.
- **Double-booking is impossible by design**, guarded by three independent layers:
  1. role + slot-state check inside the booking service,
  2. the slot row locked inside a database transaction (`select_for_update`),
  3. a unique constraint on the appointment's slot plus a unique `(doctor, start_at)` slot key.
- **Role separation** (patient / doctor / administrator) with genuine server-side checks, not just
  hidden buttons: only patients can book, and a patient only ever sees their own appointments.
- **Validation and error messages fully in Persian**, including a custom password-length validator
  because Django's Persian locale does not translate that message.
- **26 automated tests, all green** (`python manage.py test`).

## Tech stack

| Layer | Choice |
|---|---|
| Language | Python 3.13 |
| Framework | Django 6.1.4 |
| Database | SQLite |
| Persian dates | `jdatetime` (Jalali conversion + font-safe Persian digits) |
| Frontend | Django templates + hand-written RTL CSS (no JS framework) |
| Tests | Django test framework (26 tests) |

## Features

| Feature | Status |
|---|---|
| Patient / doctor registration with Persian validation messages | Implemented |
| Login with e-mail **or** username, logout, hashed passwords (PBKDF2) | Implemented |
| Doctor profile (specialty, visit fee, slot duration) created at registration | Implemented |
| Automatic generation of free time slots for the coming days (idempotent service) | Implemented |
| Doctor list with free-slot counts, search by name and specialty filter | Implemented |
| Doctor profile page with free slot table and Jalali dates | Implemented |
| Booking with Persian confirmation message and atomic slot locking | Implemented |
| Rejection of a second booking attempt on the same slot | Implemented |
| Patient appointment list (upcoming / past / cancelled) | Implemented |
| Cancelling an upcoming appointment and releasing the slot | Implemented |
| Django admin for specialties, doctors, users, slots and appointments | Implemented |
| Patient profile editing, doctor-facing slot management UI | **Not implemented yet** |
| Rescheduling an appointment to another slot | **Not implemented yet** |
| Reminders by SMS/e-mail, payments, insurance | **Out of scope** |

The features marked “not implemented yet” are honestly absent from the code — this repository is a
partial product, not a finished system.

## Quick start

```bash
git clone https://github.com/AmirrezaSaadi/doctor-appointment-booking.git
cd doctor-appointment-booking

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate        # create the database
python manage.py seed_demo      # specialties, doctors, patients, 420 free slots
python manage.py runserver      # http://127.0.0.1:8000/
```

The Django admin is at `http://127.0.0.1:8000/admin/`.

### Demo accounts (created by `seed_demo`)

| Role | Username / e-mail | Password |
|---|---|---|
| Administrator | `admin` | `Admin@12345` |
| Doctor | `sara.mohammadi@example.com` | `Doctor@1234` |
| Patient | `nima.sharifi@example.com` | `Patient@1234` |
| Patient (for the concurrency test) | `zahra@example.com` | `Patient@1234` |

## Tests

```bash
python manage.py test -v 2
```

The suite covers registration and validation (incomplete name, duplicate e-mail, malformed phone,
weak/mismatched passwords), login success and failure, doctor search and specialty filtering,
successful booking, rejection of a second booking for the same slot, the database-level unique
constraint, booking a past slot, cancellation releasing the slot, refusal to cancel a past
appointment, and the fact that a patient cannot read or cancel another patient's appointment.

A full run takes roughly four minutes because every test user gets a real PBKDF2 hash. To iterate
faster, run a single class: `python manage.py test booking.tests.BookingTests -v 2`.

## Data model

| Model | Purpose |
|---|---|
| `User` (custom, extends `AbstractUser`) | One table for patients and doctors, distinguished by `role` |
| `Specialty` | Medical specialty, used for filtering |
| `DoctorProfile` | Professional data of a doctor (1-to-1 with `User`) |
| `TimeSlot` | A bookable slot; unique key `(doctor, start_at)` |
| `Appointment` | A booked slot; unique `slot` (1-to-1) prevents double booking |

## Project layout

```
manage.py
config/                    # settings, urls, wsgi, asgi
booking/
  models.py                # User, Specialty, DoctorProfile, TimeSlot, Appointment
  views.py                 # pages + booking / cancellation flow
  forms.py                 # registration, login, search forms with Persian validation
  services.py              # slot generation, atomic reserve/cancel
  validators.py            # Persian password-length validator
  persian_utils.py         # Jalali conversion + Persian digits
  admin.py                 # back-office registration
  urls.py
  tests.py                 # 26 automated tests
  migrations/0001_initial.py
  management/commands/seed_demo.py
  templatetags/persian.py  # Jalali / digit filters for templates
templates/                 # RTL Persian templates
static/css/style.css       # RTL stylesheet
```

## Architecture notes

- `booking/services.py` holds the transactional logic: `build_slots_for_doctor()` is idempotent, and
  `reserve_slot()` / `cancel_appointment()` run inside `transaction.atomic()` with a row lock. Views
  stay thin and only translate domain errors into Persian messages.
- Time is stored in the `Asia/Tehran` time zone and rendered through Jalali filters, so the stored
  data stays unambiguous while the UI reads naturally for Persian users.
- `LANGUAGES = [("fa", "فارسی")]` is intentional: with `LocaleMiddleware`, a browser sending
  `Accept-Language: en-US` would otherwise force English strings into a Persian interface.

## Roadmap

Next sprints of the course project:

1. Patient profile editing and a doctor-facing slot management screen.
2. Rescheduling an appointment to another free slot.
3. A dedicated doctor dashboard for daily/weekly appointments.
4. Performance targets, backup policy and final regression pass.

**Planned language migration (nothing implemented yet):** after the current sprints, we intend to
evaluate rewriting the **server side in Go**. The motivation is better concurrency handling and
lower resource usage for the booking service when many patients request the same popular slots at
once — exactly the race this project already defends against inside a single Django process. The
plan is to keep the database schema and the HTTP endpoints stable so the existing templates keep
working and the migration can happen endpoint by endpoint. Today, **100 % of this repository is
Python/Django**; Go is only a future direction, not a current dependency.

---

## خلاصه فارسی

این مخزن پیاده‌سازی تمرین درس مهندسی نرم‌افزار (اسپرینت ۱) سامانه نوبت‌دهی پزشک با **Django** و
پایگاه داده **SQLite** است. بیمار می‌تواند ثبت‌نام کند، پزشکان را ببیند و جست‌وجو کند، بازه‌های
زمانی آزاد را مشاهده کند و نوبت بگیرد؛ همچنین نوبت‌های آینده و گذشته خود را می‌بیند و می‌تواند
نوبت آینده را لغو کند. ثبت نوبت با تراکنش، قفل رکورد و محدودیت یکتایی پایگاه داده محافظت می‌شود،
بنابراین یک بازه زمانی هرگز به دو بیمار داده نمی‌شود. رابط کاربری فارسی و راست‌چین است و تاریخ‌ها
به‌صورت شمسی نمایش داده می‌شوند.

### اجرای پروژه

```bash
python -m venv .venv
.venv\Scripts\activate          # در لینوکس/مک: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

### آزمایش‌ها

```bash
python manage.py test -v 2
```

۲۶ آزمون خودکار برای ثبت‌نام، ورود، اعتبارسنجی، جست‌وجوی پزشکان، رزرو نوبت، جلوگیری از رزرو
هم‌زمان، لغو نوبت و کنترل دسترسی بیماران نوشته شده است.

### برنامه فنی آینده

پس از پایان اسپرینت‌های جاری، تیم بررسی می‌کند که بخش سرور سامانه به زبان **Go** منتقل شود؛ هدف،
اجرای هم‌زمانی بهتر و مصرف کمتر منابع در شرایط رزرو هم‌زمان است. در این صورت ساختار جدول‌های
پایگاه داده و واسط‌های HTTP ثابت می‌مانند تا رابط کاربری فعلی بدون تغییر باقی بماند. در حال حاضر
هیچ بخشی از پروژه با Go نوشته نشده و کل این مخزن Python/Django است.
