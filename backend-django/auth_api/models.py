import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(
        max_length=10, 
        choices=[('USER', 'User'), ('ADMIN', 'Admin')], 
        default='USER'
    )


class Mailbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mailboxes')
    email_address = models.EmailField(unique=True)
    encrypted_password = models.BinaryField()  # Encrypted app password

    def __str__(self):
        return self.email_address
