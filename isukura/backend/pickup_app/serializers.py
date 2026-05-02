from rest_framework import serializers
from .models import Pickup


class PickupSerializer(serializers.ModelSerializer):
    collector_info = serializers.SerializerMethodField()
    request_info   = serializers.SerializerMethodField()

    class Meta:
        model = Pickup
        fields = ['id', 'request', 'request_info', 'collector', 'collector_info',
                  'assigned_time', 'accepted_time', 'completed_time', 'notes']
        read_only_fields = ['assigned_time']

    def get_collector_info(self, obj):
        c = obj.collector
        return {
            'id': c.id,
            'username': c.username,
            'first_name': c.first_name,
            'last_name': c.last_name,
            'phone': c.phone,
            'name': f"{c.first_name} {c.last_name}".strip() or c.username,
        }

    def get_request_info(self, obj):
        req = obj.request
        u = req.user
        return {
            'id': req.id,
            'waste_type': req.waste_type,
            'urgency': req.urgency,
            'status': req.status,
            'address': req.address,
            'station_name': req.station_name,
            'latitude': req.latitude,
            'longitude': req.longitude,
            'description': req.description,
            'created_at': req.created_at.isoformat(),
            'user_info': {
                'id': u.id,
                'first_name': u.first_name,
                'last_name': u.last_name,
                'phone': u.phone,
                'username': u.username,
            }
        }
