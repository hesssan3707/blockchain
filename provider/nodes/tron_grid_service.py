from .provider_base_service import ProviderBaseService
from tronpy import Tron
from provider.enums import BlockchainName
import logging
from tronpy.providers import HTTPProvider
from tronpy.keys import PrivateKey
from provider.models import Provider
import requests
from utils.response import ErrorResponse
from user.models.currency import Currency
from django.apps import apps

from user.models.blockchian import Blockchain
import trontxsize
import os
from tronpy.abi import trx_abi
from django.db.models import F
import json
from django.db import IntegrityError
from tronpy.keys import to_base58check_address
from tronpy.abi import tron_abi
import time

class TronGridService(ProviderBaseService):
    TRON_FEE_WALLET = {
        "address": os.environ.get("TRON_SMALL_WITHDRAWAL_PUBLIC_KEY"),
        "private_key": os.environ.get("TRON_SMALL_WITHDRAWAL_PRIVATE_KEY"),
    }
    def __init__(self):
        super().__init__()
        self.provider = self.get_provider_by_name(self.provider_names.TRON_GRID.value)
        self.blockchain_name = BlockchainName
        self.tron = Tron(network="mainnet")

    def get_base_url(self):
        return self.provider.url

    def get_api_key(self):
        return self.provider.api_key

    def get_transaction_detail_with_transaction_hash(self, transaction_hash):
        pass

    def get_transaction_fee_with_transaction_hash(self, transaction_hash):
        pass

    def get_account_bandwidth(self, account_address):
        try:
            account = self.tron.get_account_resource(account_address)
            free_bandwidth = (
                account["freeNetLimit"] + account.get("NetLimit", 0)
            ) - account.get("freeNetUsed", 0)
            return free_bandwidth
        except Exception as e:
            return 0

    def get_energy_bandwidth_price(self):
        response = requests.get("https://api.trongrid.io/wallet/getchainparameters")
        parameters = response.json()["chainParameter"]
        energy_price = next(
            param["value"] for param in parameters if param["key"] == "getEnergyFee"
        )
        bandwidth_price = parameters[3]["value"] / 1000_000
        return energy_price, bandwidth_price

    def calculate_transaction_fee(self, transaction_data):
        energy_price, bandwidth_price = self.get_energy_bandwidth_price()
        txsize = trontxsize.get_tx_size(
            {
                "raw_data": transaction_data["transaction"]._raw_data,
                "signature": transaction_data["transaction"]._signature,
            }
        )
        bandwidth_points = txsize * bandwidth_price
        if transaction_data["symbol"] == "TRX":
            return bandwidth_points
        contract = self.get_token_contract(transaction_data["symbol"])
        txn = contract.functions.transfer(
            transaction_data["recipient_address"],
            int(transaction_data["amount"] * 1_000_000),
        )
        with_owner = txn.with_owner(transaction_data["recipient_address"]).build()
        value = with_owner.to_json()["raw_data"]["contract"][0]["parameter"]["value"]
        data = bytes.fromhex(value["data"])
        function = contract.get_function_by_selector(data[:4])
        params = trx_abi.decode(["address", "uint256"], data[4:])
        constant_contract_result = self.tron.trigger_constant_contract(
            owner_address=transaction_data["sender_address"],
            contract_address=contract.contract_address,
            function_selector="transfer(address,uint256)",
            parameter=function._prepare_parameter(*params),
        )
        energy_need = constant_contract_result["energy_used"]
        energy_points = (energy_need * energy_price) / 1000_000
        total_fee = bandwidth_points + energy_points
        return total_fee


    @staticmethod
    def get_transferable_token_balance():
        WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
        return (
            WalletBalance.objects.select_related("wallet", "currency")
            .filter(
                wallet__is_active=True,
                wallet__blockchain__name="TRON",
                wallet__private_key__isnull=False,
                currency__type="token",
            )
            .annotate(min_withdraw_amount=F("currency__min_withdrawal_amount"))
            .filter(network_balance__gte=F("min_withdraw_amount"))
        )

    @staticmethod
    def get_transferable_coin_balance():
        WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
        return (
            WalletBalance.objects.select_related("wallet", "currency")
            .filter(
                wallet__is_active=True,
                wallet__blockchain__name="TRON",
                wallet__private_key__isnull=False,
                currency__type="coin",
            )
            .annotate(min_withdraw_amount=F("currency__min_withdrawal_amount"))
            .filter(network_balance__gte=F("min_withdraw_amount"))
        )

    def transaction_fee_process(self, transaction_data):
        if transaction_data["symbol"] != "TRX":
            contract = self.get_token_contract(transaction_data["symbol"])
            transaction = self.build_token_transaction(
                transaction_data["recipient_address"],
                transaction_data["amount"],
                contract,
                transaction_data["private_key"],
            )

        else:
            transaction = self.build_transaction(
                transaction_data["sender_address"],
                transaction_data["recipient_address"],
                transaction_data["amount"],
            )
        signed_transaction = self.sign_transaction(
            transaction, transaction_data["private_key"]
        )
        transaction_data["transaction"] = signed_transaction

        if transaction_data["symbol"] != "TRX":
            self._create_transaction(
                os.environ.get("TRON_SMALL_WITHDRAWAL_PUBLIC_KEY"),
                transaction_data["sender_address"],
                self.calculate_transaction_fee(transaction_data),
                "TRX",
                "network_fee",
                self.set_private_key(os.environ.get("TRON_WITHDRAWAL_PRIVATE_KEY")),
            )
            return 0
        else:
            free_bandwidth = self.get_account_bandwidth(
                transaction_data["sender_address"]
            )
            if free_bandwidth > 300:
                return 0
            else:
                return self.calculate_transaction_fee(transaction_data)

    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol=None,
        tx_type="withdrawal",
        private_key=None,
        sync_transaction=False,
        transaction_hash=None,
        user=None,
    ):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        try:
            blockchain = Blockchain.objects.get(name="TRON")
            currency = Currency.objects.get(symbol=token_symbol, blockchain=blockchain)
            wallet = Wallet.objects.get(
                public_key=sender_address, blockchain=blockchain
            )
        except Exception:
            wallet = None

        transaction = Transaction.objects.create(
            currency=currency,
            blockchain=blockchain,
            user=user or wallet.user,
            wallet=wallet,
            value=amount,
            type=tx_type,
            status="waiting",
            external_wallet=recipient_address,
            transaction_hash=transaction_hash,
        )
        if sync_transaction is True:
            hash = self._create_transaction(
                wallet,
                recipient_address,
                amount,
                token_symbol,
                tx_type,
            )
            transaction.transaction_hash = hash
            transaction.save()
        return transaction

    def create_transaction_with_private_key(
        self,
        sender_address,
        sender_private_key,
        recipient_address,
        amount,
        token_symbol="TRX",
        tx_type="withdrawal",
    ):
        pass

    @staticmethod
    def set_private_key(private_key):
        return PrivateKey(bytes.fromhex(private_key))

    def build_transaction(self, sender_wallet, recipient_wallet, amount):
        transaction_builder = (
            self.tron.trx.transfer(
                sender_wallet, recipient_wallet, int(amount * 1_000_000)
            )
            .memo("")
            .build()
        )
        return transaction_builder

    @staticmethod
    def sign_transaction(transaction_builder, private_key):
        return transaction_builder.sign(private_key)

    def broadcast_transaction(self, signed_transaction):
        try:
            result = self.tron.broadcast(signed_transaction)
            return result.get("txid")
        except Exception as e:
            raise ErrorResponse(f"Tron Broadcast Operation Failed {e}")

    def get_token_contract(self, symbol):
        token = self.get_currency_with_symbol(symbol, self.blockchain_name.TRON.name)

        if not token.token_address:
            raise ErrorResponse(symbol)

        address = token.token_address
        return self.tron.get_contract(address)

    @staticmethod
    def build_token_transaction(recipient_wallet, amount, contract, private_key):
        transaction_builder = (
            contract.functions.transfer(recipient_wallet, int(amount * 1_000_000))
            .with_owner(private_key.public_key.to_base58check_address())
            .fee_limit(30_000_000)
            .memo("")
            .build()
        )
        return transaction_builder

    def health_check(self):
        try:
            response = self.tron.get_block(1)
            if "blockID" in response:
                return True
        except Exception as e:
            logging.error(f"Tron_grid Health check failed: {e}")
        return False

    def get_transaction_status_with_hash(self, transaction_hash: str):
        try:
            transaction = self.tron.get_transaction(transaction_hash)

            if transaction["ret"][0]["contractRet"] == "SUCCESS":
                return True
            else:
                return False

        except Exception as e:
            raise ErrorResponse(f"Error: {str(e)}")

    def get_coin_balance(self, wallet_public_key):
        return self.tron.get_account_balance(wallet_public_key)

    def get_token_balance(self, wallet_public_key, token_obj):
        contract = self.tron.get_contract(token_obj.token_address)
        decimals = contract.functions.decimals()
        balance = contract.functions.balanceOf(wallet_public_key)
        return balance / 10**decimals


    def get_fee_price_in_network_coin(self):
        pass

    def create_wallet(self):
        pass

    def create_batch_request(self, block_nmbers=None):
        batch_payload = []
        if block_nmbers:
            # for get missing blocks
            for block_number in block_nmbers:
                batch_payload.append(
                    {
                        "jsonrpc": "2.0",
                        "method": "eth_getBlockByNumber",
                        "params": [hex(block_number), True],
                        "id": block_number,
                    }
                )
            return json.dumps(batch_payload)

        info = requests.get("https://api.trongrid.io/wallet/getnodeinfo").json()
        block_num = int(info["block"].split(",ID:", 1)[0].replace("Num:", "", 1))
        number = 0
        for block_number in range(block_num - 20, block_num):
            batch_payload.append(
                {
                    "jsonrpc": "2.0",
                    "method": "eth_getBlockByNumber",
                    "params": [hex(block_number), True],
                    "id": block_number,
                }
            )

        return json.dumps(batch_payload)

    def fetch_missing_blocks_data(self, blocks):
        block_list = sorted(blocks)
        response_data = []
        for i in range(0, len(blocks), 100):
            chunk = block_list[i : i + 100]
            batch_payload = self.create_batch_request(chunk)
            response = requests.post(
                "https://api.trongrid.io/jsonrpc",
                data=batch_payload,
                headers={"Content-Type": "application/json"},
            )
            response_data.extend(response.json())
        return response_data

    def fetch_blocks_data(self):
        batch_payload = self.create_batch_request()
        response = requests.post(
            "https://api.trongrid.io/jsonrpc",
            data=batch_payload,
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def get_transaction_currency_amount(
        self, blockchain, tx, wallet_addresses, transaction_hashes
    ):
        if (
            int(tx["value"], 16) > 0
            and tx["to"]
            and to_base58check_address(tx["to"]) in wallet_addresses
            or to_base58check_address(tx["from"]) in wallet_addresses
            or tx["hash"][2:] in transaction_hashes
        ):
            Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
            to_address = to_base58check_address(tx["to"])
            currency = Currency.objects.get(blockchain=blockchain, symbol="TRX")
            amount = int(tx["value"], 16) / (10**6)
            try:
                wallet = Wallet.objects.get(
                    public_key=to_address, blockchain=blockchain
                )
            except:
                wallet = None
            return currency, amount, wallet

        # Check for token transfer
        if (
            tx["input"][:10] == "0xa9059cbb"
        ):  # Method ID for `transfer(address,uint256)`
            decoded = tron_abi.decode_abi(
                ["address", "uint256"], bytes.fromhex(tx["input"][10:])
            )
            to_address = to_base58check_address(decoded[0])
            from_address = to_base58check_address(tx["from"])
            if (
                to_address not in wallet_addresses
                or from_address not in wallet_addresses
            ):
                return None, None, None
            try:

                currency = Currency.objects.get(
                    blockchain=blockchain,
                    token_address=to_base58check_address(tx["to"]),
                )
                token_value = decoded[1] / (10**6)
                try:
                    wallet = Wallet.objects.get(
                    public_key=to_address, blockchain=blockchain
                    )
                except:
                    wallet = None
                return currency, token_value, wallet
            except:
                pass
        return None, None, None

    def check_block_data(self, missing_blocks=None):
        transactions_to_create = []
        transactions_to_update = []
        block_histories_to_create = []
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        BlockHistory = apps.get_model(app_label="wallet", model_name="BlockHistory")
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="TRON")
        wallet_list = Wallet.objects.filter(blockchain=blockchain).values_list(
            "public_key", flat=True
        )
        exist_transactions = Transaction.objects.filter(
            blockchain=blockchain, status="waiting"
        ).values_list("transaction_hash", flat=True)
        if missing_blocks:
            blocks_data = self.fetch_missing_blocks_data(missing_blocks)
        else:
            blocks_data = self.fetch_blocks_data()
        for block in blocks_data:
            block_histories_to_create.append(
                BlockHistory(number=block["id"], blockchain=blockchain)
            )
            for tx in block["result"]["transactions"]:
                currency, amount, wallet = self.get_transaction_currency_amount(
                    blockchain, tx, wallet_list, exist_transactions
                )
                if currency:
                    if not Transaction.objects.filter(
                        transaction_hash=tx["hash"][2:]
                    ).exists():
                        transactions_to_create.append(
                            Transaction(
                                currency=currency,
                                blockchain=blockchain,
                                user=wallet.user,
                                wallet=wallet,
                                transaction_hash=tx["hash"][2:],
                                value=amount,
                                type="deposit",
                                status="success",
                                external_wallet=to_base58check_address(tx["from"]),
                            )
                        )
                    else:
                        transactions_to_update.append(tx["hash"][2:])

        try:
            if transactions_to_create:
                Transaction.objects.bulk_create(transactions_to_create)

            if transactions_to_update:
                Transaction.objects.filter(
                    transaction_hash__in=transactions_to_update
                ).update(status="success")
            if block_histories_to_create:
                BlockHistory.objects.bulk_create(block_histories_to_create)

        except IntegrityError:
            pass

    def _create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="TRX",
        tx_type="withdrawal",
    ):
        try:
            private_key = os.environ.get("TRON_SMALL_WITHDRAWAL_PRIVATE_KEY")
            private_key = self.set_private_key(private_key)
            # fee = self.transaction_fee_process(
            #     {
            #         "sender_address": sender_address,
            #         "recipient_address": recipient_address,
            #         "amount": amount,
            #         "symbol": token_symbol,
            #         "private_key": private_key,
            #     }
            # )
            # if tx_type == "balance_collector":
            #     amount -= fee
            #     if amount <= 0:
            #         raise ValueError("Insufficient balance to cover the fee.")
            if token_symbol != "TRX":

                contract = self.get_token_contract(token_symbol)
                transaction = self.build_token_transaction(
                    recipient_address, amount, contract, private_key
                )

            else:
                transaction = self.build_transaction(
                    sender_address, recipient_address, amount
                )

            signed_transaction = self.sign_transaction(transaction, private_key)
            transaction_hash = self.broadcast_transaction(signed_transaction)
            return True, transaction_hash
        except Exception as e:
            return False, e
