from django.db.models import Count, Q
from django.shortcuts import render

from .models import Device

def dashboard(request):
	counts = Device.objects.aggregate(total=Count('pk'), locations=Count('location', distinct=True),
		online=Count('pk', filter=Q(status=Device.Status.ONLINE)),
		offline=Count('pk', filter=Q(status=Device.Status.OFFLINE)))
	sites = Device.objects.values('location').annotate(total=Count('pk'),
		online=Count('pk', filter=Q(status=Device.Status.ONLINE))).order_by('location')
	return render(request, 'devices/dashboard.html', {'counts': counts, 'sites': sites})


def inventory(request):
	devices = Device.objects.order_by('device_id')
	search = request.GET.get('q', '').strip()
	kind = request.GET.get('device_type', '')
	status = request.GET.get('status', '')
	if search:
		devices = devices.filter(Q(device_name__icontains=search) | Q(device_id__icontains=search) |
			Q(ip_address__icontains=search) | Q(location__icontains=search))
	if kind in Device.Type.values:
		devices = devices.filter(device_type=kind)
	if status in Device.Status.values:
		devices = devices.filter(status=status)
	return render(request, 'devices/device_list.html', {'devices': devices, 'q': search,
		'device_type': kind, 'status': status, 'types': Device.Type.values, 'statuses': Device.Status.values})
