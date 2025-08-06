import graphene
from graphene_django import DjangoObjectType
from django.contrib.auth import authenticate
from graphql_jwt.shortcuts import get_token
from banking.models import User, Account, Transaction
import random
from django.db import IntegrityError, transaction
from decimal import Decimal


class UserType(DjangoObjectType):
    class Meta:
        model = User
        exclude = ('password',)

class AccountType(DjangoObjectType):
    class Meta:
        model = Account

class TransactionType(DjangoObjectType):
    class Meta:
        model = Transaction

# Queries
class Query(graphene.ObjectType):
    users = graphene.List(UserType)

    def resolve_users(self, info):
        return User.objects.all()
    
    accounts = graphene.List(AccountType)

    def resolve_accounts(self, info):
        user = info.context.user
        if not user.is_authenticated:
            raise Exception("Autenticacion requerida!")
        return Account.objects.filter(user=user)

# Mutations
class RegisterUser(graphene.Mutation):
    class Arguments: 
        username = graphene.String(required=True)
        password = graphene.String(required=True)
        email = graphene.String(required=True)
    
    user = graphene.Field(UserType)
    token = graphene.String()

    def mutate(self, info, username, password, email):
        user = User.objects.create_user(
            username=username, 
            password=password, 
            email=email
        )
        token = get_token(user)
        return RegisterUser(user=user, token=token)

class CreateAccount(graphene.Mutation):
    class Arguments:
        user_id = graphene.Int(required=True, name="userId")
        initial_balance = graphene.Float(default_value=0.0)
    
    account = graphene.Field(AccountType)

    def mutate(self, info, user_id, initial_balance):  # ¡Corregido: coma en lugar de punto!
        user = User.objects.get(id=user_id)
        account_number = str(random.randint(1000000000, 9999999999))
        account = Account.objects.create(  # ¡Corregido: "objects" en lugar de "object"!
            user=user,
            account_number=account_number,
            balance=Decimal(str(initial_balance))
        )
        return CreateAccount(account=account)
class Login(graphene.Mutation):
    class Arguments:
        username = graphene.String(required=True)
        password = graphene.String(required=True)

    token = graphene.String()

    def mutate(self,info, username, password):
        user = authenticate(username=username, password=password)
        if not user: 
            raise Exception("Credenciales invalidas")
        return Login(token=get_token(user))

class Deposit(graphene.Mutation):
    class Arguments:
        account_number = graphene.String(required=True)
        amount = graphene.Float(required=True)

    success = graphene.Boolean()

    def mutate(self, info, account_number, amount):
        account = Account.objects.get(account_number=account_number)
        account.balance += Decimal(amount)
        account.save()
        return Deposit(success=True)

class TransferMoney(graphene.Mutation):
    class Arguments:
        source_account = graphene.String(required=True)
        destination_account = graphene.String(required=True)
        amount = graphene.Float(required=True)
        description = graphene.String()
    
    success = graphene.Boolean()
    message = graphene.String()

    @transaction.atomic
    def mutate(self, info, source_account, destination_account, amount, description=None):
        user = info.context.user
        amount_decimal = Decimal(str(amount))

        try:
            source = Account.objects.get(
                account_number = source_account,
                user=user

            )
            destination = Account.objects.get(
                account_number= destination_account

            )

            if source.balance < amount_decimal:
                raise Exception("Saldo insuficiente")
            
            source.balance -= amount_decimal
            destination.balance += amount_decimal

            Transaction.objects.create(
                account = source,
                amount =- amount_decimal,
                transaction_type = 'TRANSFER',
                destination_account= destination_account,
                description= description or f"Transferencia a {destination_account}"
            )

            Transaction.objects.create(
                account = destination,
                amount=amount_decimal,
                transaction_type='TRANSFER',
                destination_account=source_account,
                description=description or f"Tranferencia de {source_account}"
            )

            source.save()
            destination.save()

            return TransferMoney(success=True, message="Transferencia Exitosa!")
        
        except Account.DoesNotExist:
            raise Exception("Cuenta no encontrada")
        except Exception as e:
            raise Exception(f"Error en la transferencia: {str(e)}")


# Unión de todas las mutations
class Mutation(graphene.ObjectType):
    register_user = RegisterUser.Field()
    create_account = CreateAccount.Field()
    login = Login.Field()
    deposit = Deposit.Field()
    transfer_money = TransferMoney.Field()
    

schema = graphene.Schema(query=Query, mutation=Mutation)