from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required


def login_page(request):
    if request.user.is_authenticated:
        return redirect(f'/{request.user.role}/dashboard/')
    return render(request, 'auth/login.html')


@login_required(login_url='/login/')
def customer_dashboard(request):
    if request.user.role != 'customer':
        return redirect(f'/{request.user.role}/dashboard/')
    return render(request, 'customer/dashboard.html', {'user': request.user})


@login_required(login_url='/login/')
def collector_dashboard(request):
    if request.user.role != 'collector':
        return redirect(f'/{request.user.role}/dashboard/')
    return render(request, 'collector/dashboard.html', {'user': request.user})


@login_required(login_url='/login/')
def admin_dashboard(request):
    if request.user.role != 'admin':
        return redirect(f'/{request.user.role}/dashboard/')
    return render(request, 'admin/dashboard.html', {'user': request.user})
