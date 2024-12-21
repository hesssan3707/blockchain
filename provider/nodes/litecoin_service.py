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


class LTCTx(Tx):
    @classmethod
    def parse(class_, f):
        """Parse a Bitcoin transaction Tx.
        :param f: a file-like object that contains a binary streamed transaction
        """
        (version,) = parse_struct("L", f)
        v1 = ord(f.read(1))
        is_segwit = v1 == 0
        has_mweb = False
        if is_segwit:
            flag = ord(f.read(1))
            if flag == 0:
                raise ValueError("bad flag in segwit")
            has_mweb = flag & 0x8 != 0
            is_segwit = flag & 0x1 != 0
            v1 = None
        count = parse_satoshi_int(f, v=v1)
        txs_in = []
        for i in range(count):
            txs_in.append(class_.TxIn.parse(f))
        count = parse_satoshi_int(f)
        txs_out = []
        for i in range(count):
            txs_out.append(class_.TxOut.parse(f))
        if is_segwit:
            for tx_in in txs_in:
                stack = []
                count = parse_satoshi_int(f)
                for i in range(count):
                    stack.append(parse_satoshi_string(f))
                tx_in.witness = stack
        if has_mweb:
            mweb_tx_type = ord(f.read(1))
            if mweb_tx_type:
                # TODO: read serialized MWEB transaction data
                # TODO: save this away
                pass
        (lock_time,) = parse_struct("L", f)
        return class_(version, txs_in, txs_out, lock_time)


class LTCBlock(Block):
    Tx = LTCTx
class LitecoinService(ProviderBaseService):
    LTC_FEE_WALLET = {
        "address": os.environ.get("LTC_WITHDRAWAL_PUBLIC_KEY"),
        "private_key": os.environ.get("LTC_WITHDRAWAL_PRIVATE_KEY"),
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

    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="LTC",
        tx_type="withdrawal",
        private_key=None,
        sync_transaction=False,
        transaction_hash=None,
        user=None,
    ):
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        try:
            blockchain = Blockchain.objects.get(name="LTC")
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
                wallet,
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
        token_symbol="BNB",
        tx_type="withdrawal",
    ):
        pass

    @staticmethod
    def set_private_key(private_key):
        return PrivateKey(bytes.fromhex(private_key))

    def get_current_fee_per_byte(self):
        response = requests.get("https://api.blockcypher.com/v1/ltc/main")
        data = response.json()
        fee_per_kb = data.get("medium_fee_per_kb", 100000)
        fee_per_byte = fee_per_kb / 1024
        return fee_per_byte

    def estimate_transaction_size(self, num_inputs, num_outputs):
        return num_inputs * 180 + num_outputs * 34 + 10

    def calculate_network_fee(self, amount):
        fee_per_byte = self.get_current_fee_per_byte()  # Implement this method
        transaction_size = self.estimate_transaction_size(
            num_inputs=5, num_outputs=2
        )  # Adjust inputs/outputs as needed
        fee = fee_per_byte * transaction_size
        fee_in_ltc = fee / 10**8
        return fee_in_ltc

    def build_transaction(self, sender_address, recipient_wallet, amount, fee):
        private_key = os.environ.get("LTC_SMALL_WITHDRAWAL_PRIVATE_KEY")
        amount_in_satoshis = int(amount * 10**8)
        fee_in_satoshis = int(fee * 10**8)
        unspent_transactions = self.get_unspent_transactions(sender_address)
        total_unspent_value = sum([utxo.coin_value for utxo in unspent_transactions])
        total_required = amount_in_satoshis + fee_in_satoshis

        if total_unspent_value < total_required:
            raise ValueError("Insufficient funds to cover the amount and fee.")


        change_amount = total_unspent_value - total_required
        req_output_transactions = [(recipient_wallet, amount_in_satoshis)]
        if change_amount > 0:
            req_output_transactions.append((sender_address, change_amount))

        tx = create_signed_tx(
            ltc_network,
            unspent_transactions,
            req_output_transactions,
            [private_key],
            fee=fee,
        )
        return tx


    def get_unspent_transactions(self, wallet_address):
        spendables = []
        url = f"https://api.blockcypher.com/v1/ltc/main/addrs/{wallet_address}?unspentOnly=true&includeScript=true"
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:109.0) Gecko/20100101 Firefox/118.0"
        }
        response = requests.get(url, headers=headers)
        if response.status_code == 200:
            data = response.json()
            unspends = data.get("txrefs") or data.get("unconfirmed_txrefs")
            for txn in unspends:
                coin_value = txn.get("value")
                script = h2b(txn.get("script"))
                previous_hash = h2b_rev(txn.get("tx_hash"))
                previous_index = txn.get("tx_output_n")
                spendables.append(
                    LTCTx.Spendable(coin_value, script, previous_hash, previous_index)
                )
            return spendables
        else:
            raise ErrorResponse(message=response.json()["message"])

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
        sender_address,
        recipient_address,
        amount,
        token_symbol="LTC",
        tx_type="withdrawal",
    ):
        try:
            fee = self.calculate_network_fee(amount)
            if tx_type == "balance_collector":
                fee = self.calculate_network_fee(amount)
                amount_to_send = amount - fee
                if amount_to_send <= 0:
                    raise ValueError(
                        "Amount after fee deduction must be greater than zero."
                    )
            else:
                amount_to_send = amount
            transaction = self.build_transaction(
                sender_address,
                recipient_address,
                amount_to_send,
                fee,
            )
            transaction_hash = self.broadcast_transaction(transaction)
            return True, transaction_hash["tx"]["hash"]
        except Exception as e:
            return False, e

    def get_latest_block_number(self):
        payload = json.dumps(
            {
                "method": "getblockcount",
                "params": [],
                "jsonrpc": "1.0",
                "id": 0,
            }
        )
        response = requests.post(
            "https://go.getblock.io/d1c4959c9ba9443098ce8586ddb7c583",
            data=payload,
        )
        result = response.json()
        if response.status_code != 200 or result.get("error"):
            print(f"Error fetching block count: {result.get('error')}")
            return None

        return int(result["result"])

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
            "https://go.getblock.io/d1c4959c9ba9443098ce8586ddb7c583",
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
                "https://go.getblock.io/d1c4959c9ba9443098ce8586ddb7c583",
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
            "https://go.getblock.io/d1c4959c9ba9443098ce8586ddb7c583",
            json=batch_payload,
            headers={"Content-Type": "application/json"},
        )
        return response.json()

    def get_transaction_currency_amount(
        self, blockchain, tx, wallet_addresses, transaction_hashes
    ):
        for vout in tx.get("vout", []):
            script_pub_key = vout.get("scriptPubKey", {})
            addresses = script_pub_key.get("addresses", [])
            for address in addresses:
                if address in wallet_addresses or tx["txid"] in transaction_hashes:
                    Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
                    currency = Currency.objects.get(blockchain=blockchain, symbol="LTC")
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
        blockchain = Blockchain.objects.get(name="LTC")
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
                Transaction.objects.bulk_create(transactions_to_create)
            if transactions_to_update:
                Transaction.objects.filter(
                    transaction_hash__in=transactions_to_update
                ).update(status="success")
            if block_histories_to_create:
                BlockHistory.objects.bulk_create(block_histories_to_create)
        except IntegrityError:
            pass

    def get_coin_balance(self, wallet_public_key):
        try:
            response = requests.get(
                f"https://api.blockcypher.com/v1/ltc/main/addrs/{wallet_public_key}",
                headers={"Content-Type": "application/json"},
            )
            return float(response.json()["final_balance"] / 10**8)

        except requests.RequestException as e:
            raise ErrorResponse(f"Error in get_eth_balance: {e}")
        except (KeyError, ValueError) as e:
            raise ErrorResponse(f"Error in extracting data for ETH balance: {e}")

