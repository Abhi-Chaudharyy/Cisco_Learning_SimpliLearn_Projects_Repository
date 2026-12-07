from io import StringIO

from django.contrib import admin
from django.core.management import call_command
from django.contrib.auth.models import Permission, User
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device

class DeviceTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.router = Device.objects.create(device_id='LAB-R', device_name='Edge Router',
			device_type=Device.Type.ROUTER, ip_address='10.1.1.1', location='Chennai')
		cls.server = Device.objects.create(device_id='LAB-S', device_name='Build Node',
			device_type=Device.Type.SERVER, ip_address='10.1.1.2', location='Mumbai', status=Device.Status.OFFLINE)

	def test_model_defaults_and_label(self):
		self.assertEqual(self.router.status, 'Online')
		self.assertIsNotNone(self.router.created_at)
		self.assertEqual(str(self.router), 'LAB-R: Edge Router')

	def test_dashboard_and_inventory(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['counts'], dict(total=2, online=1, offline=1, locations=2))
		inventory = self.client.get(reverse('devices:inventory'))
		self.assertContains(inventory, 'LAB-S')
		add_url = reverse('admin:devices_device_add')
		self.assertContains(inventory, add_url)
		self.assertRedirects(self.client.get(add_url), reverse('admin:login') + '?next=' + add_url)

	def test_search_and_combined_filters(self):
		for search in ('edge', 'lab-r', '10.1.1.1', 'chennai'):
			params = {'q': search, 'device_type': 'Router', 'status': 'Online'}
			response = self.client.get(reverse('devices:inventory'), params)
			self.assertEqual(list(response.context['devices']), [self.router])
		for params in ({'q': 'not found'}, {'device_type': 'Server', 'status': 'Online'}):
			self.assertContains(self.client.get(reverse('devices:inventory'), params), 'No devices match')

	def test_empty_views(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(set(response.context['counts'].values()), {0})
		self.assertContains(self.client.get(reverse('devices:inventory')), 'No devices registered.')

	def test_unique_device_id(self):
		with self.assertRaises(IntegrityError), transaction.atomic():
			self.router.pk = None
			self.router.save(force_insert=True)

	def test_admin_registration_permissions_search_and_filters(self):
		self.assertTrue(admin.site.is_registered(Device))
		staff = User.objects.create_user(username='test-operator', is_staff=True)
		staff.user_permissions.set(Permission.objects.filter(content_type__app_label='devices'))
		self.client.force_login(staff)
		add_url = reverse('admin:devices_device_add')
		self.assertContains(self.client.get(reverse('admin:index')), add_url)
		self.assertContains(self.client.get(add_url), 'name="device_name"')
		listing = reverse('admin:devices_device_changelist')
		for params in ({'q': 'LAB-R'}, {'q': 'Edge'}, {'q': '10.1.1.1'},
					   {'status__exact': 'Online', 'device_type__exact': 'Router'}):
			response = self.client.get(listing, params)
			self.assertContains(response, reverse('admin:devices_device_change', args=[self.router.pk]))
			self.assertNotContains(response, reverse('admin:devices_device_change', args=[self.server.pk]))


class SeedTests(TestCase):
	def seed(self):
		output = StringIO()
		call_command('seed_devices', stdout=output)
		return output.getvalue().strip()

	def test_seed_twice_and_dashboard(self):
		self.assertEqual(self.seed(), 'Created: 15; existing: 0; current total: 15')
		before = list(Device.objects.order_by('pk').values())
		self.assertEqual(self.seed(), 'Created: 0; existing: 15; current total: 15')
		self.assertEqual(list(Device.objects.order_by('pk').values()), before)
		for kind in Device.Type.values:
			self.assertEqual(Device.objects.filter(device_type=kind).count(), 5)
		self.assertEqual(self.client.get('/').context['counts'], dict(total=15, online=11, offline=4, locations=5))

	def test_existing_learner_records_are_preserved(self):
		for key in ('RTR-01', 'MY-OWN-ID'):
			Device.objects.create(device_id=key, device_name='Learner host', device_type='Server',
				status='Offline', ip_address='10.99.0.5', location='My lab')
		originals = list(Device.objects.order_by('pk').values())
		self.assertEqual(self.seed(), 'Created: 14; existing: 1; current total: 16')
		for row in originals:
			self.assertEqual(Device.objects.values().get(pk=row['id']), row)
