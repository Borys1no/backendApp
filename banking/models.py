from django.db import models
from django.contrib.auth.models import AbstractUser
from decimal import Decimal
#Extender el modelo de usuario predeterminado 

class User (AbstractUser):
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.TextField(blank=True, null=True)

    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        related_name="banking_user_set",
        related_query_name="banking_user",
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        related_name="banking_user_set",
        related_query_name="banking_user",
    )

#Modelo para cuentas bancarias

class Account(models.Model):
    user=models.ForeignKey(User, on_delete=models.CASCADE, related_name='accounts')
    account_number = models.CharField(max_length=20, unique=True)
    balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
        
        )
    created_at = models.DateTimeField(auto_now_add=True)

#Modelo para transacciones 

class Transaction(models.Model):
    TRANSACTION_TYPES= [
        ('DEPOSIT', 'Deposito'),
        ('WITHDRAWAL', 'Retiro'),
        ('TRANSFER', 'Transferencia'),
    ]
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='transactions')

    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    description = models.CharField(max_length=100, blank=True)
    destination_account = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)



