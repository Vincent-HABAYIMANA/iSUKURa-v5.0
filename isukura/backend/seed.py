import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'isukura.settings')
django.setup()

from users.models import User

ACCOUNTS = [
    # (username, phone, role, first, last, lat, lng)
    ('admin_0001', '+250780000001', 'admin',     'System',  'Admin',   -1.9441, 30.0619),
    ('col_1001',   '+250780000002', 'collector', 'Jean',    'Baptiste',-1.9441, 30.0619),
    ('col_1002',   '+250780000003', 'collector', 'Marie',   'Claire',  -1.9500, 30.0700),
    ('user_2001',  '+250780000004', 'customer',  'Alice',   'Uwera',   -1.9441, 30.0619),
    ('user_2002',  '+250780000005', 'customer',  'Bob',     'Nkusi',   -1.9480, 30.0650),
]

print("\n🌿 iSUKURa — Seeding demo accounts...\n")
for username, phone, role, fn, ln, lat, lng in ACCOUNTS:
    user, created = User.objects.get_or_create(username=username)
    user.phone = phone
    user.role = role
    user.first_name = fn
    user.last_name = ln
    user.latitude = lat
    user.longitude = lng
    user.is_active = True
    user.set_unusable_password()
    user.save()
    print(f"  {'✅ Created' if created else '🔄 Updated'}: {username} ({role}) — {fn} {ln}")

# Ensure superuser
su, created = User.objects.get_or_create(username='superadmin')
su.phone = '+250700000000'
su.role = 'admin'
su.first_name = 'Super'
su.last_name = 'Admin'
su.is_active = True
su.is_staff = True
su.is_superuser = True
su.set_password('iSUKURa@2025')
su.save()
print(f"  {'✅ Created' if created else '🔄 Updated'}: superadmin (Django superuser)")

print("""
═══════════════════════════════════════════════════════
  iSUKURa DEMO CREDENTIALS
═══════════════════════════════════════════════════════
  Role       Name              Phone / Username
  ─────────────────────────────────────────────────────
  Admin      System Admin      +250780000001 / admin_0001
  Collector  Jean Baptiste     +250780000002 / col_1001
  Collector  Marie Claire      +250780000003 / col_1002
  Customer   Alice Uwera       +250780000004 / user_2001
  Customer   Bob Nkusi         +250780000005 / user_2002
  ─────────────────────────────────────────────────────
  Django Admin:  http://127.0.0.1:8000/django-admin/
  Username:      superadmin
  Password:      iSUKURa@2025
═══════════════════════════════════════════════════════
  Login: Enter phone or username → OTP appears on screen
         (auto-fills and logs you in automatically)
═══════════════════════════════════════════════════════
""")
