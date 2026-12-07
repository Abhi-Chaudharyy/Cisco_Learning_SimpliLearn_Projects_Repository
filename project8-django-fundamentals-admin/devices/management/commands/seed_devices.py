from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


SITES = ('Chennai', 'Bengaluru', 'Hyderabad', 'Coimbatore', 'Mumbai')
PROFILES = (
    ('RTR', Device.Type.ROUTER, 'Edge Router'),
    ('SW', Device.Type.SWITCH, 'Access Switch'),
    ('SRV', Device.Type.SERVER, 'Monitoring Server'),
)
OFFLINE_IDS = {'RTR-03', 'SW-02', 'SRV-04', 'SW-05'}


class Command(BaseCommand):
    help = 'Add the 15 NetPulse lab devices without changing existing records.'

    @transaction.atomic
    def handle(self, *args, **options):
        created = existing = 0
        for site_number, location in enumerate(SITES, start=1):
            for host, (prefix, kind, role) in enumerate(PROFILES, start=1):
                device_id = f'{prefix}-{site_number:02d}'
                _, inserted = Device.objects.get_or_create(device_id=device_id, defaults={
                    'device_name': f'{location} {role}', 'device_type': kind,
                    'ip_address': f'10.8.{site_number}.{host}', 'location': location,
                    'status': Device.Status.OFFLINE if device_id in OFFLINE_IDS else Device.Status.ONLINE,
                })
                if inserted:
                    created += 1
                else:
                    existing += 1
        self.stdout.write(f'Created: {created}; existing: {existing}; current total: {Device.objects.count()}')