from django.db import models

class Device(models.Model):
	class Type(models.TextChoices):
		ROUTER = 'Router'
		SWITCH = 'Switch'
		SERVER = 'Server'

	class Status(models.TextChoices):
		ONLINE = 'Online'
		OFFLINE = 'Offline'

	device_id = models.CharField(max_length=20, unique=True)
	device_name = models.CharField(max_length=100)
	device_type = models.CharField(max_length=12, choices=Type.choices)
	ip_address = models.GenericIPAddressField()
	status = models.CharField(max_length=12, choices=Status.choices, default=Status.ONLINE)
	location = models.CharField(max_length=100)
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f'{self.device_id}: {self.device_name}'
