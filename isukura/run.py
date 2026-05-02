#!/usr/bin/env python3
"""
iSUKURa — Quick Start Script
Run this to set up and launch the platform.
"""
import os, sys, subprocess

BASE = os.path.dirname(os.path.abspath(__file__))
MANAGE = os.path.join(BASE, 'backend', 'manage.py')

def run(cmd, cwd=None):
    return subprocess.run(cmd, shell=True, cwd=cwd or os.path.join(BASE, 'backend'))

print("\n🌿 iSUKURa — On-Demand Waste Collection Platform\n")

print("📦 Installing dependencies...")
run("pip install django djangorestframework django-cors-headers --break-system-packages -q")

print("🗃️  Running migrations...")
run("python manage.py migrate --run-syncdb -q")

print("🌱 Seeding demo data...")
run("python seed.py")

print("🚀 Starting server at http://127.0.0.1:8000\n")
print("=" * 50)
print("  Login page:    http://127.0.0.1:8000/login/")
print("  Django Admin:  http://127.0.0.1:8000/django-admin/")
print()
print("  DEMO ACCOUNTS (use phone OR username):")
print("  Admin:     +250780000001  /  admin_0001")
print("  Collector: +250780000002  /  col_1001")
print("  Customer:  +250780000004  /  user_2001")
print("=" * 50)
print("  (OTP is shown in the login form — dev mode)")
print("  Press Ctrl+C to stop\n")

run("python manage.py runserver 0.0.0.0:8000")
