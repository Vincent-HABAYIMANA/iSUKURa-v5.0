from rest_framework import serializers
from .models import WasteRequest


class WasteRequestSerializer(serializers.ModelSerializer):
    user_info          = serializers.SerializerMethodField()
    assigned_collector = serializers.SerializerMethodField()

    class Meta:
        model = WasteRequest
        fields = [
            'id', 'user', 'user_info', 'waste_type', 'urgency', 'status',
            'description', 'latitude', 'longitude', 'address', 'station_name',
            'cancellation_reason', 'cancelled_by',
            'created_at', 'updated_at', 'assigned_collector'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at', 'cancelled_by']

    def validate(self, data):
        if self.instance is None:
            lat = data.get('latitude')
            lng = data.get('longitude')
            addr = data.get('address', '').strip()
            if not lat or not lng:
                raise serializers.ValidationError(
                    {'location': 'Latitude and longitude are required.'}
                )
            if not addr:
                raise serializers.ValidationError(
                    {'address': 'Address or station name is required.'}
                )
        return data

    def get_user_info(self, obj):
        u = obj.user
        return {
            'id': u.id,
            'first_name': u.first_name,
            'last_name': u.last_name,
            'phone': u.phone,
            'username': u.username,
        }

    def get_assigned_collector(self, obj):
        pickup = obj.pickups.filter(completed_time__isnull=True).order_by('-assigned_time').first()
        if not pickup:
            pickup = obj.pickups.order_by('-assigned_time').first()
        if pickup:
            c = pickup.collector
            return {
                'id': c.id,
                'username': c.username,
                'phone': c.phone,
                'name': f"{c.first_name} {c.last_name}".strip() or c.username,
                'pickup_id': pickup.id,
            }
        return None
