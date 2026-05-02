from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils import timezone
from .models import Pickup
from .serializers import PickupSerializer
from requests_app.models import WasteRequest
from users.models import User
from alert_app.models import Alert


class PickupListView(APIView):
    def get(self, request):
        user = request.user
        if user.role == 'collector':
            qs = Pickup.objects.filter(collector=user)
        elif user.role == 'admin':
            qs = Pickup.objects.all()
        else:
            return Response({'error': 'Forbidden'}, status=403)
        return Response(PickupSerializer(qs, many=True).data)

    def post(self, request):
        """Admin assigns/reassigns a collector to a request."""
        if request.user.role != 'admin':
            return Response({'error': 'Forbidden'}, status=403)

        req_id = request.data.get('request')
        collector_id = request.data.get('collector')

        try:
            req = WasteRequest.objects.get(pk=req_id)
            collector = User.objects.get(pk=collector_id, role='collector', is_active=True)
        except (WasteRequest.DoesNotExist, User.DoesNotExist):
            return Response({'error': 'Request or active collector not found.'}, status=404)

        # Remove existing active pickup (reassign)
        old_pickups = req.pickups.filter(completed_time__isnull=True)
        for op in old_pickups:
            Alert.objects.create(
                user=op.collector,
                title='Pickup Reassigned',
                message=f'Pickup for request #{req.id} has been reassigned by admin.',
                request=req
            )
        old_pickups.delete()

        pickup = Pickup.objects.create(request=req, collector=collector)
        req.status = 'assigned'
        req.save()

        Alert.objects.create(
            user=collector,
            title='New Pickup Assigned',
            message=f'Admin assigned you: {req.get_waste_type_display()} at {req.address}.',
            request=req
        )
        Alert.objects.create(
            user=req.user,
            title='Collector Assigned',
            message=f'Your request #{req.id} has been assigned to {collector.get_full_name() or collector.username}.',
            request=req
        )
        return Response(PickupSerializer(pickup).data, status=201)


class PickupDetailView(APIView):
    def get(self, request, pk):
        try:
            pickup = Pickup.objects.get(pk=pk)
            if request.user.role == 'collector' and pickup.collector != request.user:
                return Response({'error': 'Forbidden'}, status=403)
        except Pickup.DoesNotExist:
            return Response({'error': 'Not found'}, status=404)
        return Response(PickupSerializer(pickup).data)

    def patch(self, request, pk):
        try:
            pickup = Pickup.objects.get(pk=pk)
        except Pickup.DoesNotExist:
            return Response({'error': 'Not found'}, status=404)

        if request.user.role == 'collector' and pickup.collector != request.user:
            return Response({'error': 'Forbidden'}, status=403)

        action = request.data.get('action')
        now = timezone.now()

        if action == 'accept':
            pickup.accepted_time = now
            pickup.request.status = 'in_progress'
            pickup.request.save()
            name = pickup.collector.get_full_name() or pickup.collector.username
            Alert.objects.create(
                user=pickup.request.user,
                title='Collector On The Way',
                message=f'{name} accepted your request and is on the way.',
                request=pickup.request
            )
        elif action == 'complete':
            pickup.completed_time = now
            pickup.request.status = 'completed'
            pickup.request.save()
            Alert.objects.create(
                user=pickup.request.user,
                title='Pickup Completed ✅',
                message='Your waste has been collected successfully!',
                request=pickup.request
            )

        if 'notes' in request.data:
            pickup.notes = request.data['notes']

        pickup.save()
        return Response(PickupSerializer(pickup).data)
