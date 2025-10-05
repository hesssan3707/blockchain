import os
import requests
from wallet.models.wallet import Wallet
from user.models import User
from blockchain.models import Blockchain
from provider.nodes.provider_founder_service import ProviderFounderService


class Nobitex:

    def get_wallet_address(self, blockchain_name, check_db=True, just_ex_wallet=False):
        if check_db:
            try:
                return Wallet.objects.get(
                    blockchain__name=blockchain_name,
                    exchange_wallet=True,
                    description="Nobitex",
                ).public_key
            except Exception:
                pass
        headers = {"Authorization": f"Token {os.environ.get('NOBITEX_IP_KEY')}"}
        data = {"currency": blockchain_name.lower()}
        response = requests.post(
            "https://api.nobitex.ir/users/wallets/generate-address",
            headers=headers,
            data=data,
        )
        if response.status_code == 200:
            try:
                data = response.json()
                user, _ = User.objects.get_or_create(identifier="nobitex")
                blockchain = Blockchain.objects.get(name=blockchain_name)
                return Wallet.objects.create(
                    user=user,
                    blockchain=blockchain,
                    public_key=data["address"],
                    exchange_wallet=True,
                    description="Nobitex",
                ).public_key
            except:
                pass
        if not just_ex_wallet:
            safe_wallets = {
                "BSC": os.environ.get("BSC_SAFE_WALLET_PUBLIC_KEY"),
                "ETH": os.environ.get("ETH_SAFE_WALLET_PUBLIC_KEY"),
                "TRON": os.environ.get("TRON_SAFE_WALLET_PUBLIC_KEY"),
                "BTC": os.environ.get("BTC_SAFE_WALLET_PUBLIC_KEY"),
                "LTC": os.environ.get("LTC_SAFE_WALLET_PUBLIC_KEY"),
            }

            return safe_wallets.get(blockchain_name)
        else:
            return None

    def withdrawal(
        self,
        recipient_address: str,
        amount: float,
        blockchain_name: str,
        currency_symbol: str,
        user_identifier: str,
        agreed_fee: float,
    ):
        exchange_wallet = self.get_wallet_address(blockchain_name, just_ex_wallet=True)
        user = User.objects.get(identifier=user_identifier)
        final_amount = amount - agreed_fee
        provider = ProviderFounderService().choose_worthiest_provider(blockchain_name)

        transaction_object = provider.create_transaction(
            exchange_wallet,
            recipient_address,
            final_amount,
            currency_symbol,
            sync_transaction=False,
            user=user,
        )
        wallet_id = self.get_wallet_id(blockchain_name)
        headers = {"Authorization": f"Token {os.environ.get('NOBITEX_IP_KEY')}"}
        data = {
            "wallet": wallet_id,
            "amount": final_amount,
            "address": recipient_address,
        }
        response = requests.post(
            "https://api.nobitex.ir/users/wallets/withdraw",
            headers=headers,
            data=data,
        )
        if response.status_code == 200:
            try:
                data = response.json()
                if data["status"] == "failed":
                    transaction_object.status = "failed"
                    transaction_object.description = data["message"]
                    transaction_object.save()
            except Exception as ex:
                transaction_object.status = "failed"
                transaction_object.description = data["message"]
                transaction_object.save()
        transaction_object.status = "success"
        transaction_object.description = data["message"]
        transaction_object.save()
        return transaction_object.uuid

    def get_wallet_id(self, symbol):
        headers = {"Authorization": f"Token {os.environ.get('NOBITEX_IP_KEY')}"}
        response = requests.get(
            f"https://api.nobitex.ir/v2/wallets?currencies={symbol.lower()}",
            headers=headers,
        )
        if response.status_code == 200:
            try:
                data = response.json()
                return data["wallets"][symbol]["id"]
            except:
                pass
        return None
