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
from pycoin.symbols.ltc import network as ltc_network
from pycoin.coins.bitcoin import Tx
from pycoin.encoding.hexbytes import b2h_rev, h2b, h2b_rev
from pycoin.coins.tx_utils import create_signed_tx
from pycoin.block import Block
from pycoin.coins.bitcoin.Tx import Tx
from pycoin.satoshi.satoshi_int import parse_satoshi_int
from pycoin.satoshi.satoshi_string import parse_satoshi_string
from pycoin.satoshi.satoshi_struct import parse_struct
from xrpl.wallet import Wallet as XRPLWallet
from xrpl.models.transactions import Payment, Memo
from xrpl.utils import xrp_to_drops, drops_to_xrp
from xrpl.transaction import sign, submit_and_wait
from xrpl.clients import JsonRpcClient
from xrpl.core.keypairs import derive_classic_address
from xrpl.wallet import generate_faucet_wallet
from xrpl.ledger import get_latest_validated_ledger_sequence
from xrpl.account import get_next_valid_seq_number
from xrpl.models.requests import AccountTx


class RippleService(ProviderBaseService):

    def __init__(self):
        super().__init__()
        self.blockchain_name = BlockchainName
        self.server = "https://s2.ripple.com:51234/"
        self.client = JsonRpcClient("https://s2.ripple.com:51234/")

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

    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="XRP",
        tx_type="withdrawal",
        memo=None,
        private_key=None,
        sync_transaction=False,
        transaction_hash=None,
        user=None,
    ):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="XRP")
        currency = Currency.objects.get(symbol=token_symbol, blockchain=blockchain)
        try:
            Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
            sender_wallet = Wallet.objects.get(
                public_key=sender_address, blockchain=blockchain
            )
        except Exception:
            sender_wallet = None

        transaction = Transaction.objects.create(
            currency=currency,
            blockchain=blockchain,
            wallet=sender_wallet,
            value=amount,
            type=tx_type,
            user=user or sender_wallet.user,
            status="waiting",
            external_wallet=recipient_address,
            transaction_hash=transaction_hash,
            memo=memo,
        )
        if sync_transaction is True:
            hash = self._create_transaction(
                sender_wallet,
                recipient_address,
                amount,
                token_symbol,
                tx_type,
                memo=memo,
            )
            transaction.transaction_hash = hash
        transaction.save()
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
        token_symbol="BNB",
        tx_type="withdrawal",
    ):
        pass

    @staticmethod
    def set_private_key(private_key):
        return PrivateKey(bytes.fromhex(private_key))

    def calculate_network_fee(self, amount):
        fee_per_byte = self.get_current_fee_per_byte()  # Implement this method
        transaction_size = self.estimate_transaction_size(
            inputs=1, outputs=2
        )  # Adjust inputs/outputs as needed
        fee = fee_per_byte * transaction_size
        fee_in_ltc = fee / 10**8
        return fee_in_ltc

    def build_transaction(self, sender_wallet, recipient_wallet, amount, fee):
        amount_in_satoshis = int(amount * 10**8)
        fee_in_satoshis = fee
        unspent_transactions = self.get_unspent_transactions(sender_wallet.public_key)
        total_unspent_value = sum([utxo.coin_value for utxo in unspent_transactions])
        total_required = amount_in_satoshis + fee_in_satoshis

        if total_unspent_value < total_required:
            raise ValueError("Insufficient funds to cover the amount and fee.")

        change_amount = total_unspent_value - total_required
        req_output_transactions = [(recipient_wallet, amount_in_satoshis)]
        if change_amount > 0:
            req_output_transactions.append((sender_wallet.public_key, change_amount))

        tx = create_signed_tx(
            ltc_network,
            unspent_transactions,
            req_output_transactions,
            [sender_wallet.private_key],
        )
        return tx

    def broadcast_transaction(self, signed_transaction):
        data = {"tx": signed_transaction.as_hex()}

        response = requests.post(
            "https://api.blockcypher.com/v1/ltc/main/txs/push",
            data=json.dumps(data).encode("utf8"),
        )
        return response.json()

    def get_fee_price_in_network_coin(self):
        pass

    def create_wallet(self):
        pass

    def _create_transaction(
        self,
        sender_wallet,
        recipient_address,
        amount,
        token_symbol="XRP",
        tx_type="withdrawal",
        memo=None,
    ):
        sender_wallet_secret = os.environ.get("XRP_SMALL_WITHDRAWAL_SEED")
        try:
            sender_wallet = XRPLWallet.from_secret(sender_wallet_secret)
            current_validated_ledger = get_latest_validated_ledger_sequence(self.client)
            payment_txn = Payment(
                account=sender_wallet.classic_address,
                destination=recipient_address,
                amount=xrp_to_drops(amount),
                last_ledger_sequence=current_validated_ledger + 20,
                sequence=get_next_valid_seq_number(sender_wallet.address, self.client),
                fee="10",
                destination_tag=int(memo),
            )

            tx_payment_signed = sign(payment_txn, sender_wallet)
            tx_response = submit_and_wait(tx_payment_signed, self.client)
            result = tx_response.result
            return True, result["hash"]
        except Exception as e:
            return False, e

    def get_latest_block_number(self):
        from xrpl.models.requests import Ledger

        response = self.client.request(Ledger(ledger_index="validated"))
        return response.result["ledger"]["ledger_index"]

    def fetch_blocks_data(self):
        endpoint = "https://s2.ripple.com:51234/"
        payload = {
            "method": "account_tx",
            "params": [
                {
                    "account": os.environ.get("XRP_MAIN_WALLET_PUBLIC_KEY"),
                    "ledger_index_min": -1,
                    "ledger_index_max": -1,
                    "limit": 100,
                }
            ],
        }

        response = requests.post(endpoint, json=payload).json()
        return response["result"]["transactions"]

    def check_block_data(self):
        transactions_to_create = []
        transactions_to_update = []
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="XRP")
        currency = Currency.objects.get(blockchain=blockchain, symbol="XRP")
        transactions = self.fetch_blocks_data()
        for transaction in transactions:
            tx_data = transaction["tx"]
            meta = transaction["meta"]
            validated = transaction.get("validated", False)
            tx_type = tx_data.get("TransactionType")
            if tx_type != "Payment":
                continue
            tx_hash = tx_data["hash"]
            amount_in_drops = tx_data.get("Amount")
            memo = tx_data.get("DestinationTag")
            amount_in_xrp = int(amount_in_drops) / 1000000.0
            tx_result = meta["TransactionResult"]
            if validated and tx_result == "tesSUCCESS":
                new_status = "success"
            elif not validated:
                new_status = "waiting"
            else:
                new_status = "failed"

            try:
                existing_tx = Transaction.objects.get(transaction_hash=tx_hash)
                # Update only if status changed or previously waiting
                if existing_tx.status != new_status:
                    existing_tx.status = new_status
                    existing_tx.save()
            except Transaction.DoesNotExist:
                try:
                    dest_wallet = Wallet.objects.get(
                        memo=memo,
                        public_key=os.environ.get("XRP_MAIN_WALLET_PUBLIC_KEY"),
                        blockchain=blockchain,
                    )
                except Wallet.DoesNotExist:
                    # Destination not in our DB, we ignore this transaction
                    continue
                transactions_to_create.append(
                    Transaction(
                        currency=currency,
                        blockchain=blockchain,
                        wallet=dest_wallet,
                        user=dest_wallet.user,
                        transaction_hash=tx_hash,
                        value=amount_in_xrp,
                        type="deposit",
                        status=new_status,
                    )
                )
        try:
            if transactions_to_create:
                Transaction.objects.bulk_create(transactions_to_create)
            if transactions_to_update:
                Transaction.objects.filter(
                    transaction_hash__in=transactions_to_update
                ).update(status="success")
        except IntegrityError:
            pass
