from rest_framework.views import APIView
from rest_framework.response import Response
from .models import Alert
from .serializers import AlertSerializer


class AlertListView(APIView):
    def get(self, request):
        alerts = Alert.objects.filter(user=request.user)
        return Response(AlertSerializer(alerts, many=True).data)


class AlertMarkReadView(APIView):
    def post(self, request, pk=None):
        if pk:
            Alert.objects.filter(pk=pk, user=request.user).update(is_read=True)
        else:
            Alert.objects.filter(user=request.user).update(is_read=True)
        return Response({'message': 'Marked as read.'})
