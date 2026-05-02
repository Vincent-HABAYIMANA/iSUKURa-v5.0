from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.contrib.auth import login, logout
from .models import User, OTP
from .serializers import UserSerializer, CreateUserSerializer
import random, string


def find_user(identifier):
    identifier = identifier.strip()
    user = User.objects.filter(phone=identifier).first()
    if not user:
        user = User.objects.filter(username=identifier).first()
    return user


def gen_username(role):
    prefix = {'collector': 'col_', 'admin': 'admin_'}.get(role, 'user_')
    for _ in range(20):
        u = prefix + ''.join(random.choices(string.digits, k=4))
        if not User.objects.filter(username=u).exists():
            return u
    return prefix + ''.join(random.choices(string.digits, k=6))


class RequestOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        identifier = request.data.get('identifier', '')
        if not identifier:
            return Response({'error': 'Phone number or username required.'}, status=400)
        user = find_user(identifier)
        if not user:
            return Response({'error': 'User not registered. Contact your service provider.'}, status=404)
        if not user.is_active:
            return Response({'error': 'Account is deactivated. Contact support.'}, status=403)
        user.otps.filter(is_used=False).update(is_used=True)
        otp = OTP.objects.create(user=user)
        code = otp.generate_code()
        return Response({
            'message': 'OTP sent successfully.',
            'otp_code': code,
            'dev_mode': True
        })


class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        identifier = request.data.get('identifier', '')
        code = request.data.get('otp', '').strip()
        if not identifier or not code:
            return Response({'error': 'Identifier and OTP required.'}, status=400)
        user = find_user(identifier)
        if not user:
            return Response({'error': 'User not found.'}, status=404)
        otp = user.otps.filter(is_used=False).order_by('-created_at').first()
        if not otp:
            return Response({'error': 'No OTP found. Request a new one.'}, status=400)
        otp.attempts += 1
        otp.save()
        if not otp.is_valid():
            if otp.attempts >= 3:
                return Response({'error': 'Too many attempts. Please contact support.'}, status=403)
            return Response({'error': 'OTP expired. Request a new one.'}, status=400)
        if otp.code != code:
            remaining = 3 - otp.attempts
            return Response({'error': f'Invalid OTP. {remaining} attempt(s) remaining.'}, status=400)
        otp.is_used = True
        otp.save()
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        return Response({
            'message': 'Login successful.',
            'user': UserSerializer(user).data,
            'redirect': f'/{user.role}/dashboard/'
        })


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response({'message': 'Logged out.'})


class CurrentUserView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class UserListView(APIView):
    def get(self, request):
        if request.user.role not in ['admin', 'collector']:
            return Response({'error': 'Forbidden'}, status=403)
        role = request.query_params.get('role')
        qs = User.objects.all()
        # Collectors can only see customers they created
        if request.user.role == 'collector':
            qs = qs.filter(role='customer')
        elif role:
            qs = qs.filter(role=role)
        return Response(UserSerializer(qs, many=True).data)

    def post(self, request):
        """Admin: any role. Collector: customer only."""
        if request.user.role not in ['admin', 'collector']:
            return Response({'error': 'Forbidden'}, status=403)

        serializer = CreateUserSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=400)

        role = serializer.validated_data.get('role', 'customer')
        if request.user.role == 'collector':
            role = 'customer'

        username = gen_username(role)
        validated = {k: v for k, v in serializer.validated_data.items() if k != 'role'}
        user = User(username=username, role=role, **validated)
        user.set_unusable_password()
        user.save()

        return Response({
            'message': 'User created successfully.',
            'user': UserSerializer(user).data,
            'sms_preview': f"Welcome to iSUKURa ♻. Your username is: {username}. Use your phone or username to log in at http://127.0.0.1:8000"
        }, status=201)


class UserDetailView(APIView):
    def get(self, request, pk):
        if request.user.role not in ['admin'] and request.user.id != pk:
            return Response({'error': 'Forbidden'}, status=403)
        user = User.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'Not found'}, status=404)
        return Response(UserSerializer(user).data)

    def patch(self, request, pk):
        """Admin can edit anyone. Users edit themselves."""
        if request.user.role != 'admin' and request.user.id != pk:
            return Response({'error': 'Forbidden'}, status=403)
        user = User.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'Not found'}, status=404)

        # Admin can change role, active status, all fields
        allowed = ['first_name', 'last_name', 'phone', 'latitude', 'longitude', 'house_number']
        if request.user.role == 'admin':
            allowed += ['role', 'is_active']

        data = {k: v for k, v in request.data.items() if k in allowed}
        serializer = UserSerializer(user, data=data, partial=True)
        if serializer.is_valid():
            updated = serializer.save()

            # If collector deactivated → return all their pending pickups to pending
            if 'is_active' in data and not data['is_active'] and updated.role == 'collector':
                _return_collector_requests_to_pending(updated)

            return Response(UserSerializer(updated).data)
        return Response(serializer.errors, status=400)

    def delete(self, request, pk):
        """Admin only: deactivate (soft delete)."""
        if request.user.role != 'admin':
            return Response({'error': 'Forbidden'}, status=403)
        user = User.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'Not found'}, status=404)
        if user == request.user:
            return Response({'error': 'Cannot deactivate yourself.'}, status=400)
        user.is_active = False
        user.save()
        if user.role == 'collector':
            _return_collector_requests_to_pending(user)
        return Response({'message': f'{user.get_full_name() or user.username} deactivated.'})


class UserHardDeleteView(APIView):
    """Admin permanently removes a user."""
    def delete(self, request, pk):
        if request.user.role != 'admin':
            return Response({'error': 'Forbidden'}, status=403)
        user = User.objects.filter(pk=pk).first()
        if not user:
            return Response({'error': 'Not found'}, status=404)
        if user == request.user:
            return Response({'error': 'Cannot remove yourself.'}, status=400)
        if user.role == 'collector':
            _return_collector_requests_to_pending(user)
        name = user.get_full_name() or user.username
        user.delete()
        return Response({'message': f'{name} permanently removed.'})


def _return_collector_requests_to_pending(collector):
    """When collector deactivated/deleted, return their active pickups to pending."""
    from requests_app.models import WasteRequest
    from pickup_app.models import Pickup
    from alert_app.models import Alert
    active_pickups = Pickup.objects.filter(collector=collector, completed_time__isnull=True)
    for pickup in active_pickups:
        req = pickup.request
        req.status = 'pending'
        req.save()
        pickup.delete()
        Alert.objects.create(
            user=req.user,
            title='Request Back to Pending',
            message=f'Your request #{req.id} collector was removed. It is now pending reassignment.',
            request=req
        )
    # Notify admins
    for admin in User.objects.filter(role='admin', is_active=True):
        count = active_pickups.count()
        if count:
            Alert.objects.create(
                user=admin,
                title='Collector Deactivated',
                message=f'{collector.get_full_name() or collector.username} was deactivated. {count} pickup(s) returned to pending.',
            )


class CollectorLocationUpdateView(APIView):
    """Collector updates their real-time GPS location."""
    def post(self, request):
        if request.user.role != 'collector':
            return Response({'error': 'Only collectors can update location.'}, status=403)
        lat = request.data.get('latitude')
        lng = request.data.get('longitude')
        if lat is None or lng is None:
            return Response({'error': 'latitude and longitude are required.'}, status=400)
        try:
            request.user.latitude = float(lat)
            request.user.longitude = float(lng)
            request.user.save(update_fields=['latitude', 'longitude'])
        except (ValueError, TypeError):
            return Response({'error': 'Invalid coordinates.'}, status=400)
        return Response({'message': 'Location updated.', 'latitude': request.user.latitude, 'longitude': request.user.longitude})


class MapDataView(APIView):
    """Returns map data for a specific pickup: collector + customer coordinates."""
    def get(self, request, pickup_id):
        from pickup_app.models import Pickup
        try:
            pickup = Pickup.objects.select_related('collector', 'request__user').get(pk=pickup_id)
        except Pickup.DoesNotExist:
            return Response({'error': 'Pickup not found.'}, status=404)

        # Access control
        user = request.user
        if user.role == 'customer' and pickup.request.user != user:
            return Response({'error': 'Forbidden'}, status=403)
        if user.role == 'collector' and pickup.collector != user:
            return Response({'error': 'Forbidden'}, status=403)

        collector = pickup.collector
        req = pickup.request
        return Response({
            'pickup_id': pickup.id,
            'collector': {
                'id': collector.id,
                'name': collector.get_full_name() or collector.username,
                'latitude': collector.latitude,
                'longitude': collector.longitude,
            },
            'customer': {
                'id': req.user.id,
                'name': req.user.get_full_name() or req.user.username,
                'address': req.address,
                'latitude': req.latitude,
                'longitude': req.longitude,
            },
            'request': {
                'id': req.id,
                'waste_type': req.waste_type,
                'status': req.status,
                'urgency': req.urgency,
            }
        })
