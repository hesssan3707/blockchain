from .provider_base_service import ProviderBaseService
from provider.enums import BlockchainName
import requests
from utils.response import ErrorResponse
from user.models.currency import Currency
from django.apps import apps
from user.models.blockchian import Blockchain
import os
from django.db.models import F
import json
from django.db import IntegrityError
from litecoinutils.keys import PrivateKey
from pycoin.encoding.hexbytes import h2b, h2b_rev
from pycoin.coins.tx_utils import create_signed_tx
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
        pass

    def get_api_key(self):
        pass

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
        token_symbol="BTC",
        tx_type="withdrawal",
        private_key=None,
        sync_transaction=False,
        transaction_hash=None,
        user=None,
    ):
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
            user=user or wallet.user,
            status="waiting",
            external_wallet=recipient_address,
            transaction_hash=transaction_hash,
        )
        if sync_transaction is True:
            hash = self._create_transaction(
                sender_address,
                recipient_address,
                amount,
                token_symbol,
                tx_type,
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
        token_symbol="BTC",
        tx_type="withdrawal",
    ):
        pass

    @staticmethod
    def set_private_key(private_key):
        return PrivateKey(bytes.fromhex(private_key))

    def build_transaction(self, sender_address, recipient_wallet, amount, tx_type):
        try:
            if amount <= 0.00000546:
                raise ValueError("Invalid amount")

            # Convert amount to satoshis
            amount_in_satoshis = int(amount * 1e8)

            # Get unspent transactions (UTXOs)
            unspent_transactions = self.get_unspent_transactions(sender_address)

            # Calculate fee rate and estimated transaction size
            fee_rate = self.get_current_fee_rate()
            tx_size = self.estimate_tx_size(
                len(unspent_transactions), 2
            )  # Assuming 2 outputs
            fee = self.calculate_fee(fee_rate, tx_size)  # Fee in satoshis

            if tx_type == "balance_collector":
                amount_to_send = amount_in_satoshis - fee
                if amount_to_send <= 0:
                    raise ValueError(
                        "Amount after fee deduction must be greater than zero."
                    )
            else:
                amount_to_send = amount_in_satoshis

            total_unspent_value = sum(
                [utxo.coin_value for utxo in unspent_transactions]
            )
            total_required = amount_to_send + fee
            if total_unspent_value < total_required:
                raise ValueError("Insufficient funds to cover the amount and fee.")

            change_amount = total_unspent_value - total_required

            # Prepare transaction outputs
            req_output_transactions = [(recipient_wallet, amount_to_send)]

            # Add change output if necessary
            dust_threshold = 546  # Satoshis
            if change_amount > dust_threshold:
                req_output_transactions.append((sender_address, change_amount))
            else:
                # Add the small change to the fee to avoid dust output
                fee += change_amount
                change_amount = 0
            private_key = os.environ.get("BTC_SMALL_WITHDRAWAL_PRIVATE_KEY")
            # Create and sign the transaction
            tx = create_signed_tx(
                btc_network,
                unspent_transactions,
                req_output_transactions,
                [private_key],
            )
            transaction_hash = self.broadcast_transaction(tx)
            return True, transaction_hash
        except Exception as e:
            return False, e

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
            raise ErrorResponse(response.json())

    def broadcast_transaction(self, signed_transaction):
        data = {"tx": signed_transaction.as_hex()}

        response = requests.post(
            "https://api.blockcypher.com/v1/btc/main/txs/push",
            data=json.dumps(data).encode("utf8"),
        )
        return response.json()["tx"]["hash"]

    def get_fee_price_in_network_coin(self):
        pass

    def create_wallet(self):
        pass


    def get_current_fee_rate(self):
        response = requests.get("https://mempool.space/api/v1/fees/recommended")
        if response.status_code != 200:
            raise Exception(f"Failed to fetch fee rates: {response.text}")
        data = response.json()
        fee_rate = data["fastestFee"]
        return fee_rate

    def estimate_tx_size(self, num_inputs, num_outputs):
        return 10 + (num_inputs * 148) + (num_outputs * 34)

    def calculate_fee(self, fee_rate_per_byte, tx_size):
        return fee_rate_per_byte * tx_size

    def _create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="BTC",
        tx_type="withdrawal",
    ):
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")

        return self.build_transaction(
            sender_address, recipient_address, amount, tx_type
        )

    def get_latest_block_number(self):
        url = "https://bitcoin-rpc.publicnode.com"
        headers = {"content-type": "application/json"}

        payload = json.dumps(
            {
                "method": "getblockcount",
                "params": [],
                "jsonrpc": "1.0",
                "id": "getblockcount",
            }
        )
        response = requests.post(url, headers=headers, data=payload)
        if response.status_code != 200:
            raise Exception(f"RPC call failed: {response.text}")
        result = response.json()
        block_count = result.get("result")
        return int(block_count)

    def create_batch_request(self, block_nmbers=None):
        batch_payload = []
        if block_nmbers:
            # for get missing blocks
            for block_number in block_nmbers:
                batch_payload.append(
                    {
                        "jsonrpc": "1.0",
                        "method": "getblockhash",
                        "params": [block_number],
                        "id": block_number,
                    }
                )
            return json.dumps(batch_payload)
        block_num = self.get_latest_block_number()
        for block_number in range(block_num - 5, block_num):
            batch_payload.append(
                {
                    "jsonrpc": "1.0",
                    "method": "getblockhash",
                    "params": [block_number],
                    "id": block_number,
                }
            )
        return json.dumps(batch_payload)

    def get_blocks_hash(self, batch_payload):
        response = requests.post(
            "https://bitcoin-rpc.publicnode.com",
            data=batch_payload,
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def fetch_missing_blocks_data(self, blocks):
        block_list = sorted(blocks)
        response_data = []
        for i in range(0, len(blocks), 100):
            chunk = block_list[i : i + 100]
            batch_payload = self.create_batch_request(chunk)
            blocks_hash = self.get_blocks_hash(batch_payload)
            hash_list = [hash["result"] for hash in blocks_hash]
            batch_payload = []
            for hash in hash_list:
                batch_payload.append(
                    {
                        "method": "getblock",
                        "params": [hash, 2],
                        "jsonrpc": "1.0",
                        "id": hash,
                    }
                )

            response = requests.post(
                "https://bitcoin-rpc.publicnode.com",
                json=batch_payload,
                headers={"Content-Type": "application/json"},
            )
            response_data.extend(response.json())
        return response_data

    def fetch_blocks_data(self):
        batch_payload = self.create_batch_request()
        blocks_hash = self.get_blocks_hash(batch_payload)
        hash_list = [hash["result"] for hash in blocks_hash]
        batch_payload = []
        for hash in hash_list:
            batch_payload.append(
                {
                    "method": "getblock",
                    "params": [hash, 2],
                    "jsonrpc": "1.0",
                    "id": hash,
                }
            )

        response = requests.post(
            "https://bitcoin-rpc.publicnode.com",
            json=batch_payload,
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def get_transaction_currency_amount(
        self, blockchain, tx, wallet_addresses, transaction_hashes
    ):
        for vout in tx.get("vout", []):
            script_pub_key = vout.get("scriptPubKey", {})
            address = script_pub_key.get("address", [])
            if address in wallet_addresses or tx["txid"] in transaction_hashes:
                Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
                currency = Currency.objects.get(blockchain=blockchain, symbol="BTC")
                amount = float(vout["value"])
                try:
                    wallet = Wallet.objects.get(
                        public_key=address, blockchain=blockchain
                    )
                except:
                    wallet = None
                return currency, amount, wallet
        return None, None, None

    def check_block_data(self, missing_blocks=None):
        transactions_to_create = []
        transactions_to_update = []
        block_histories_to_create = []

        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        BlockHistory = apps.get_model(app_label="wallet", model_name="BlockHistory")
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="BTC")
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
                BlockHistory(number=block["result"]["height"], blockchain=blockchain)
            )

            for tx in block["result"]["tx"]:
                currency, amount, wallet = self.get_transaction_currency_amount(
                    blockchain, tx, wallet_list, exist_transactions
                )
                if currency:
                    if not Transaction.objects.filter(
                        transaction_hash=tx["txid"]
                    ).exists():
                        transactions_to_create.append(
                            Transaction(
                                currency=currency,
                                blockchain=blockchain,
                                wallet=wallet,
                                user=wallet.user,
                                transaction_hash=tx["txid"],
                                value=amount,
                                type="deposit",
                                status="success",
                            )
                        )
                    else:
                        transactions_to_update.append(tx["txid"])

        try:
            if transactions_to_create:
                BlockHistory.objects.bulk_create(transactions_to_create)
            if transactions_to_update:
                Transaction.objects.filter(
                    transaction_hash__in=transactions_to_update
                ).update(status="success")
            if block_histories_to_create:
                BlockHistory.objects.bulk_create(block_histories_to_create)

        except IntegrityError:
            pass
