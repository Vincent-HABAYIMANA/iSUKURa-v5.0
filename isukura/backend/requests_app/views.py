from rest_framework.views import APIView
from rest_framework.response import Response
from .models import WasteRequest
from .serializers import WasteRequestSerializer
from users.models import User
from pickup_app.models import Pickup
from alert_app.models import Alert
import math


def find_nearest_active_collector(latitude, longitude):
    collectors = User.objects.filter(role='collector', is_active=True)
    if not collectors.exists():
        return None
    nearest = None
    min_dist = float('inf')
    for c in collectors:
        if c.latitude and c.longitude:
            dist = math.sqrt((c.latitude - latitude)**2 + (c.longitude - longitude)**2)
            if dist < min_dist:
                min_dist = dist
                nearest = c
    return nearest or collectors.first()


class WasteRequestListView(APIView):
    def get(self, request):
        user = request.user
        if user.role == 'customer':
            qs = WasteRequest.objects.filter(user=user)
        elif user.role == 'collector':
            assigned_ids = user.pickups.values_list('request_id', flat=True)
            qs = WasteRequest.objects.filter(id__in=assigned_ids)
        else:
            qs = WasteRequest.objects.all()

        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return Response(WasteRequestSerializer(qs, many=True).data)

    def post(self, request):
        if request.user.role != 'customer':
            return Response({'error': 'Only customers can submit requests.'}, status=403)

        serializer = WasteRequestSerializer(data=request.data)
        if serializer.is_valid():
            req = serializer.save(user=request.user)
            # No auto-assign: stays pending, auto-assigned after 1 hour by scheduled task
            # Notify admins of new pending request
            for admin in User.objects.filter(role='admin', is_active=True):
                Alert.objects.create(
                    user=admin,
                    title='New Pickup Request',
                    message=f'New {req.get_waste_type_display()} request from {req.user.get_full_name() or req.user.username} at {req.address}.',
                    request=req
                )
            return Response(WasteRequestSerializer(req).data, status=201)
        return Response(serializer.errors, status=400)


class WasteRequestDetailView(APIView):
    def get_object(self, pk, user):
        try:
            req = WasteRequest.objects.get(pk=pk)
            if user.role == 'customer' and req.user != user:
                return None
            if user.role == 'collector':
                if not req.pickups.filter(collector=user).exists():
                    return None
            return req
        except WasteRequest.DoesNotExist:
            return None

    def get(self, request, pk):
        req = self.get_object(pk, request.user)
        if not req:
            return Response({'error': 'Not found'}, status=404)
        return Response(WasteRequestSerializer(req).data)

    def patch(self, request, pk):
        req = self.get_object(pk, request.user)
        if not req:
            return Response({'error': 'Not found'}, status=404)

        allowed_fields = []
        if request.user.role == 'admin':
            allowed_fields = ['status', 'description', 'urgency', 'address', 'station_name']
        elif request.user.role == 'collector':
            allowed_fields = ['status']
        elif request.user.role == 'customer':
            if req.status == 'pending':
                allowed_fields = ['description', 'urgency']

        data = {k: v for k, v in request.data.items() if k in allowed_fields}
        serializer = WasteRequestSerializer(req, data=data, partial=True)
        if serializer.is_valid():
            updated = serializer.save()
            if 'status' in data:
                Alert.objects.create(
                    user=req.user,
                    title='Request Status Updated',
                    message=f'Your request #{req.id} status changed to {updated.get_status_display()}.',
                    request=req
                )
            return Response(WasteRequestSerializer(updated).data)
        return Response(serializer.errors, status=400)

    def delete(self, request, pk):
        if request.user.role not in ['admin', 'customer', 'collector']:
            return Response({'error': 'Forbidden'}, status=403)
        req = self.get_object(pk, request.user)
        if not req:
            return Response({'error': 'Not found'}, status=404)
        if req.status in ['completed']:
            return Response({'error': 'Cannot cancel a completed request.'}, status=400)

        reason = request.data.get('reason', '').strip()
        if not reason:
            return Response({'error': 'Cancellation reason is required.'}, status=400)

        req.status = 'cancelled'
        req.cancellation_reason = reason
        req.cancelled_by = request.user
        req.save()

        # Notify customer if someone else cancelled
        if request.user != req.user:
            Alert.objects.create(
                user=req.user,
                title='Request Cancelled',
                message=f'Your request #{req.id} was cancelled by {request.user.get_full_name() or request.user.role}. Reason: {reason}',
                request=req
            )
        return Response({'message': 'Request cancelled.'})


class AutoAssignView(APIView):
    """Admin triggers auto-assign for requests older than 1 hour."""
    def post(self, request):
        if request.user.role != 'admin':
            return Response({'error': 'Forbidden'}, status=403)
        from django.utils import timezone
        from datetime import timedelta
        cutoff = timezone.now() - timedelta(hours=1)
        pending = WasteRequest.objects.filter(status='pending', created_at__lte=cutoff)
        assigned_count = 0
        for req in pending:
            collector = find_nearest_active_collector(req.latitude, req.longitude)
            if collector:
                Pickup.objects.create(request=req, collector=collector)
                req.status = 'assigned'
                req.save()
                Alert.objects.create(
                    user=collector,
                    title='New Pickup Assigned',
                    message=f'Auto-assigned: {req.get_waste_type_display()} pickup at {req.address}.',
                    request=req
                )
                Alert.objects.create(
                    user=req.user,
                    title='Request Assigned',
                    message=f'Your request has been assigned to {collector.get_full_name() or collector.username}.',
                    request=req
                )
                assigned_count += 1
        return Response({'message': f'{assigned_count} request(s) auto-assigned.'})


class BulkAssignView(APIView):
    """Admin assigns multiple requests to one collector."""
    def post(self, request):
        if request.user.role != 'admin':
            return Response({'error': 'Forbidden'}, status=403)
        request_ids = request.data.get('request_ids', [])
        collector_id = request.data.get('collector')
        if not request_ids or not collector_id:
            return Response({'error': 'request_ids and collector are required.'}, status=400)
        try:
            collector = User.objects.get(pk=collector_id, role='collector', is_active=True)
        except User.DoesNotExist:
            return Response({'error': 'Collector not found or inactive.'}, status=404)

        assigned = []
        for rid in request_ids:
            try:
                req = WasteRequest.objects.get(pk=rid)
                if req.status in ['completed', 'cancelled']:
                    continue
                # Remove old active pickups
                req.pickups.filter(completed_time__isnull=True).delete()
                Pickup.objects.create(request=req, collector=collector)
                req.status = 'assigned'
                req.save()
                Alert.objects.create(
                    user=collector,
                    title='New Pickup Assigned',
                    message=f'Admin assigned you: {req.get_waste_type_display()} pickup at {req.address}.',
                    request=req
                )
                Alert.objects.create(
                    user=req.user,
                    title='Request Assigned',
                    message=f'Your request #{req.id} has been assigned to {collector.get_full_name() or collector.username}.',
                    request=req
                )
                assigned.append(rid)
            except WasteRequest.DoesNotExist:
                continue
        return Response({'message': f'{len(assigned)} request(s) assigned to {collector.get_full_name()}', 'assigned': assigned})
