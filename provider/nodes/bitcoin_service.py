from .provider_base_service import ProviderBaseService
from provider.enums import BlockchainName
import logging
import requests
from utils.response import ErrorResponse
from user.models.currency import Currency
from django.apps import apps

from user.models.blockchian import Blockchain
import os
from django.db.models import F
import json
from django.db import IntegrityError
from tronpy.keys import to_base58check_address
from tronpy.abi import tron_abi
from litecoinutils.keys import P2pkhAddress, PrivateKey, P2wpkhAddress
import hashlib
import base58
from pycoin.coins.bitcoin import Tx
from pycoin.encoding.hexbytes import b2h_rev, h2b, h2b_rev
from pycoin.coins.tx_utils import create_signed_tx
from pycoin.block import Block
from pycoin.coins.bitcoin.Tx import Tx
from pycoin.satoshi.satoshi_int import parse_satoshi_int
from pycoin.satoshi.satoshi_string import parse_satoshi_string
from pycoin.satoshi.satoshi_struct import parse_struct
from pycoin.symbols.btc import network as btc_network


class BitcoinService(ProviderBaseService):
    BTC_FEE_WALLET = {
        "address": os.environ.get("BTC_WITHDRAWAL_PUBLIC_KEY"),
        "private_key": os.environ.get("BTC_WITHDRAWAL_PRIVATE_KEY"),
    }

    def __init__(self):
        super().__init__()
        self.blockchain_name = BlockchainName

    def get_base_url(self):
        return self.provider.url

    def get_api_key(self):
        return self.provider.api_key

    def get_transaction_detail_with_transaction_hash(self, transaction_hash):
        pass

    def get_transaction_fee_with_transaction_hash(self, transaction_hash):
        pass

    def calculate_transaction_fee(self, transaction_data):
        pass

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
    ):
        private_key = (
            self.get_wallet_with_public_key(sender_address, "BTC").private_key
            if not private_key
            else private_key
        )
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        try:
            blockchain = Blockchain.objects.get(name="BTC")
            currency = Currency.objects.get(symbol=token_symbol, blockchain=blockchain)
            wallet = Wallet.objects.get(
                public_key=sender_address, blockchain=blockchain
            )
        except Exception:
            wallet = None

        transaction = Transaction.objects.create(
            currency=currency,
            blockchain=blockchain,
            wallet=wallet,
            value=amount,
            type=tx_type,
            user=wallet.user,
            status="waiting",
            external_wallet=recipient_address,
            transaction_hash=transaction_hash,
        )
        if sync_transaction is True:
            self._create_transaction(
                wallet,
                recipient_address,
                amount,
                token_symbol,
                tx_type,
            )
        return transaction

    def get_transaction_status_with_hash(self, transaction_hash: str):
        pass

    def health_check(self) -> bool:
        pass

    def create_transaction_with_private_key(
        self,
        sender_address,
        sender_private_key,
        recipient_address,
        amount,
        token_symbol="BTC",
        tx_type="withdrawal",
    ):
        pass

    @staticmethod
    def set_private_key(private_key):
        return PrivateKey(bytes.fromhex(private_key))

    def build_transaction(self, sender_wallet, recipient_wallet, amount):
        amount_in_satoshis = int(amount * 10**8)
        unspent_transactions = self.get_unspent_transactions(sender_wallet.public_key)
        total_unspent_value = sum([utxo.coin_value for utxo in unspent_transactions])
        fee = 50000  # Adjust this value as needed
        change_amount = total_unspent_value - amount_in_satoshis - fee
        req_output_transactions = [(recipient_wallet, amount_in_satoshis)]
        if change_amount > 0:
            req_output_transactions.append((sender_wallet.public_key, change_amount))

        tx = create_signed_tx(
            btc_network,
            unspent_transactions,
            req_output_transactions,
            [sender_wallet.private_key],
        )
        return tx

    def get_unspent_transactions(self, wallet_address):
        spendables = []
        url = f"https://api.blockcypher.com/v1/btc/main/addrs/{wallet_address}?unspentOnly=true&includeScript=true"
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/118.0"
        }
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            for txn in data.get("txrefs", []):
                coin_value = txn.get("value")
                script = h2b(txn.get("script"))
                previous_hash = h2b_rev(txn.get("tx_hash"))
                previous_index = txn.get("tx_output_n")

                spendables.append(
                    btc_network.tx.Spendable(
                        coin_value, script, previous_hash, previous_index
                    )
                )
            return spendables
        else:
            raise ErrorResponse(message=response.json()["message"])

    def broadcast_transaction(self, signed_transaction):
        data = {"tx": signed_transaction.as_hex()}

        response = requests.post(
            "https://api.blockcypher.com/v1/btc/main/txs/push",
            data=json.dumps(data).encode("utf8"),
        )
        return response.json()

    def get_fee_price_in_network_coin(self):
        pass

    def create_wallet(self):
        pass

    def get_balance(self):
        pass

    def _create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="BTC",
        tx_type="withdrawal",
    ):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="BTC")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        currency = Currency.objects.get(symbol=token_symbol, blockchain=blockchain)
        sender_wallet = Wallet.objects.get(public_key=sender_address)
        transaction = self.build_transaction(sender_wallet, recipient_address, amount)
        transaction_hash = self.broadcast_transaction(transaction)
        Transaction.objects.create(
            currency=currency,
            blockchain=blockchain,
            wallet=sender_wallet,
            transaction_hash=transaction_hash,
            value=amount,
            type=tx_type,
            user=sender_wallet.user,
            status="waiting",
            external_wallet=recipient_address,
        )
        return transaction_hash

    def fetch_blocks_data(self):
        batch_payload = self.create_batch_request()
        response = requests.post(
            "https://api.trongrid.io/jsonrpc",
            data=batch_payload,
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def get_transaction_currency_amount(self, blockchain, tx, wallet_addresses):
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        if (
            int(tx["value"], 16) > 0
            and tx["to"]
            and to_base58check_address(tx["to"]) in wallet_addresses
            or to_base58check_address(tx["from"]) in wallet_addresses
        ):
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

    def check_block_data(self):
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        BlockHistory = apps.get_model(app_label="wallet", model_name="BlockHistory")
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="TRON")
        wallet_list = Wallet.objects.filter(blockchain=blockchain).values_list(
            "public_key", flat=True
        )
        blocks_data = self.fetch_blocks_data()
        for block in blocks_data:
            for tx in block["result"]["transactions"]:
                currency, amount, wallet = self.get_transaction_currency_amount(
                    blockchain, tx, wallet_list
                )
                if currency:
                    if not Transaction.objects.filter(
                        transaction_hash=tx["hash"][2:]
                    ).exists():
                        Transaction.objects.create(
                            currency=currency,
                            blockchain=blockchain,
                            wallet=wallet,
                            user=wallet.user,
                            transaction_hash=tx["hash"][2:],
                            value=amount,
                            type="deposit",
                            status="success",
                            external_wallet=to_base58check_address(tx["from"]),
                        )
                    else:
                        Transaction.objects.filter(
                            transaction_hash=tx["hash"][2:]
                        ).update(status="success")

            try:
                BlockHistory.objects.create(number=block["id"], blockchain=blockchain)
            except IntegrityError:
                pass
