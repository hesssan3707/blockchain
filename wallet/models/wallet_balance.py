from django.db import models
from user.models.currency import Currency
from utils.base_model import BaseModel
from user.models.user import User
from django.apps import apps


class WalletBalance(BaseModel):
    currency = models.ForeignKey(
        Currency, on_delete=models.PROTECT, db_index=True, null=False
    )
    wallet = models.ForeignKey(
        "wallet.Wallet", on_delete=models.CASCADE, db_index=True, null=False
    )

    # blockchain balance
    network_balance = models.FloatField(default=0)

    # we show this to user
    user_balance = models.FloatField(default=0)

    @staticmethod
    def get_user_wallet_and_balance(blockchain_name, user_identifier, currency_symbol):
        try:
            Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
            user = User.objects.get(identifier=user_identifier)
            user_wallet = Wallet.objects.get(
                user=user, blockchain__name=blockchain_name
            )
            currency = Currency.objects.get(symbol=currency_symbol)
            user_balance = WalletBalance.objects.get(
                wallet=user_wallet, currency=currency
            )
            return user_wallet, user_balance
        except User.DoesNotExist:
            return None, None
        except Wallet.DoesNotExist:
            return None, None
        except Currency.DoesNotExist:
            return None, None
        except WalletBalance.DoesNotExist:
            return None, None

    @staticmethod
    def get_wallet_balance_for_coin(wallet_id):
        """
        Get the wallet balance for the 'coin' currency type.

        :param wallet_id: ID of the wallet for which to fetch the balance.
        :return: Wallet balance for the 'coin' currency type.
        """
        try:
            # Fetch the wallet balance for the specified wallet and currency type
            wallet_balance = WalletBalance.objects.get(
                wallet_id=wallet_id, currency__type="coin"
            )

            return wallet_balance.user_balance

        except WalletBalance.DoesNotExist:
            # Handle the case where the wallet balance for the specified currency type is not found
            return 0

    class Meta:
        db_table = 'wallet_wallet_balance'
