# 🌿 iSUKURa — On-Demand Waste Collection Platform

A full-stack web application connecting households, schools, hospitals, and businesses with waste collectors. Request-based, real-time, and role-aware.

---

## 📁 Folder Structure

```
isukura/
├── run.py                   ← One-click launcher
├── requirements.txt
└── backend/
    ├── manage.py
    ├── seed.py              ← Demo data loader
    ├── isukura/             ← Django project config
    │   ├── settings.py
    │   ├── urls.py
    │   └── wsgi.py
    ├── users/               ← Auth, OTP, user management
    │   ├── models.py        → User, OTP
    │   ├── views.py         → OTP login, user CRUD
    │   ├── serializers.py
    │   ├── urls.py          → API routes
    │   ├── page_urls.py     → HTML page routes
    │   └── page_views.py    → Role-based redirects
    ├── requests_app/        ← Waste collection requests
    │   ├── models.py        → WasteRequest
    │   ├── views.py         → CRUD + auto-assign logic
    │   ├── serializers.py
    │   └── urls.py
    ├── pickup_app/          ← Collector pickup tracking
    │   ├── models.py        → Pickup (accept/complete)
    │   ├── views.py
    │   ├── serializers.py
    │   └── urls.py
    ├── alert_app/           ← In-app notifications
    │   ├── models.py        → Alert
    │   ├── views.py
    │   ├── serializers.py
    │   └── urls.py
    ├── templates/
    │   ├── base.html        ← Shared layout (navbar, sidebar, notifications)
    │   ├── auth/
    │   │   └── login.html   ← OTP login page
    │   ├── customer/
    │   │   └── dashboard.html
    │   ├── collector/
    │   │   └── dashboard.html
    │   └── admin/
    │       └── dashboard.html
    └── static/
        ├── css/base.css     ← Full design system
        └── js/app.js        ← API client, utilities
```

---

## 🚀 How to Run

### Option 1 — One command
```bash
python run.py
```

### Option 2 — Manual
```bash
cd backend
pip install -r ../requirements.txt
python manage.py migrate
python seed.py
python manage.py runserver
```

Open: **http://127.0.0.1:8000**

---

## 🔑 Demo Accounts

| Role      | Username    | Phone           |
|-----------|-------------|-----------------|
| Admin     | admin_0001  | +250780000001   |
| Collector | col_1001    | +250780000002   |
| Collector | col_1002    | +250780000003   |
| Customer  | user_2001   | +250780000004   |
| Customer  | user_2002   | +250780000005   |

**Login flow:** Enter phone or username → OTP appears in a green box (dev mode) → auto-fills → logs you in → redirected to your role's dashboard.

---

## 🗺️ System Architecture

```
CLIENT LAYER
  Browser → login.html / customer/dashboard / collector/dashboard / admin/dashboard

API LAYER (Django REST Framework)
  /api/auth/        → OTP login, user management
  /api/requests/    → Waste request CRUD
  /api/pickups/     → Collector accept/complete
  /api/alerts/      → In-app notifications

DATA LAYER (SQLite)
  users_user        → All users with roles
  users_otp         → One-time passwords
  requests_wasterequest → Collection requests
  pickup_app_pickup → Pickup records
  alert_app_alert   → Notifications
```

---

## 🗃️ Database Schema

### users_user
| Field        | Type    | Notes                          |
|-------------|---------|--------------------------------|
| id          | int PK  |                                |
| username    | string  | Auto-generated (user_XXXX)     |
| phone       | string  | Unique, used for login         |
| role        | enum    | customer / collector / admin   |
| first_name  | string  |                                |
| last_name   | string  |                                |
| latitude    | float   | Optional                       |
| longitude   | float   | Optional                       |
| house_number| string  | Optional address                |
| is_active   | bool    |                                |
| created_at  | datetime|                                |

### users_otp
| Field      | Type    | Notes                     |
|-----------|---------|---------------------------|
| user_id   | FK      |                           |
| code      | string  | 6-digit                   |
| created_at| datetime| Expires in 5 minutes      |
| is_used   | bool    |                           |
| attempts  | int     | Max 3 attempts            |

### requests_wasterequest
| Field      | Type  | Notes                                         |
|-----------|-------|-----------------------------------------------|
| user_id   | FK    |                                               |
| waste_type| enum  | general/recyclable/organic/hazardous/electronic/bulky |
| urgency   | enum  | normal/urgent/emergency                        |
| status    | enum  | pending→assigned→in_progress→completed/cancelled |
| address   | string|                                               |
| latitude  | float |                                               |
| longitude | float |                                               |
| description| text |                                               |
| created_at| datetime|                                             |

### pickup_app_pickup
| Field         | Type     | Notes                       |
|--------------|----------|-----------------------------|
| request_id   | FK       |                             |
| collector_id | FK       |                             |
| assigned_time| datetime | Auto set on creation        |
| accepted_time| datetime | Set when collector accepts  |
| completed_time| datetime| Set when collector completes|
| notes        | text     |                             |

### alert_app_alert
| Field      | Type    | Notes           |
|-----------|---------|-----------------|
| user_id   | FK      |                 |
| title     | string  |                 |
| message   | text    |                 |
| is_read   | bool    |                 |
| request_id| FK (opt)|                 |
| created_at| datetime|                 |

---

## 🔌 REST API Endpoints

### Authentication
| Method | Endpoint                  | Auth | Description             |
|--------|--------------------------|------|-------------------------|
| POST   | /api/auth/request-otp/   | No   | Request OTP             |
| POST   | /api/auth/verify-otp/    | No   | Verify OTP, get session |
| POST   | /api/auth/logout/         | Yes  | Logout                  |
| GET    | /api/auth/me/             | Yes  | Current user info       |
| GET    | /api/auth/users/          | Admin| List users (filter ?role=) |
| POST   | /api/auth/users/          | Admin/Collector | Create user |
| GET    | /api/auth/users/<id>/     | Yes  | User detail             |
| PATCH  | /api/auth/users/<id>/     | Yes  | Update user             |
| DELETE | /api/auth/users/<id>/     | Admin| Deactivate user         |

### Requests
| Method | Endpoint              | Auth | Description               |
|--------|-----------------------|------|---------------------------|
| GET    | /api/requests/        | Yes  | List (scoped by role)     |
| POST   | /api/requests/        | Customer | Create + auto-assign  |
| GET    | /api/requests/<id>/   | Yes  | Detail                    |
| PATCH  | /api/requests/<id>/   | Yes  | Update (role-limited)     |
| DELETE | /api/requests/<id>/   | Customer/Admin | Cancel request |

### Pickups
| Method | Endpoint             | Auth      | Description              |
|--------|----------------------|-----------|--------------------------|
| GET    | /api/pickups/        | Collector/Admin | List pickups        |
| POST   | /api/pickups/        | Admin     | Manual assign            |
| GET    | /api/pickups/<id>/   | Collector/Admin | Pickup detail       |
| PATCH  | /api/pickups/<id>/   | Collector | action: accept/complete  |

### Alerts
| Method | Endpoint                | Auth | Description         |
|--------|------------------------|------|---------------------|
| GET    | /api/alerts/           | Yes  | List my alerts      |
| POST   | /api/alerts/read/      | Yes  | Mark all as read    |
| POST   | /api/alerts/<id>/read/ | Yes  | Mark one as read    |

---

## 🎯 Feature Coverage

| Feature                       | Status |
|-------------------------------|--------|
| OTP-based login (no password) | ✅     |
| Role-based dashboards         | ✅     |
| Customer request submission   | ✅     |
| Auto collector assignment     | ✅     |
| Manual admin assignment       | ✅     |
| Collector accept/complete     | ✅     |
| Real-time status tracking     | ✅     |
| In-app notification system    | ✅     |
| Admin user management         | ✅     |
| SMS preview (dev mode)        | ✅     |
| Nearest collector algorithm   | ✅     |
| Request history & filtering   | ✅     |
| Request cancellation          | ✅     |
| User deactivation             | ✅     |

---

## 🔐 Security Notes

- OTP valid for 5 minutes, single-use only
- Max 3 OTP attempts before lockout
- Session-based authentication (Django sessions)
- Role-based access control on every endpoint
- No passwords stored (OTP-only)
- In production: replace OTP popup with real SMS gateway (MTN MoMo API / Africa's Talking)
