from .provider_base_service import ProviderBaseService
from web3 import Web3
import requests
import json
from provider.enums import BlockchainName
import logging
from utils.response import ErrorResponse
from user.models.currency import Currency
from django.apps import apps
from user.models.blockchian import Blockchain
from django.db.models import F
import os
from django.db import IntegrityError


class EtherscanService(ProviderBaseService):
    ETH_FEE_WALLET = {
        "address": os.environ.get("ETH_WITHDRAWAL_PUBLIC_KEY"),
        "private_key": os.environ.get("ETH_WITHDRAWAL_PRIVATE_KEY"),
    }

    def __init__(self):
        super().__init__()
        self.provider = self.get_provider_by_name(self.provider_names.ETHERSCAN.value)
        self.blockchain_name = BlockchainName
        self.web3 = Web3(Web3.HTTPProvider("https://ethereum.publicnode.com"))

    def get_base_url(self):
        return self.provider.url

    def get_api_key(self):
        return self.provider.api_key

    def broadcast_transaction(self, signed_transaction):
        return self.web3.eth.send_raw_transaction(signed_transaction.rawTransaction)

    def create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="ETH",
        tx_type="withdrawal",
        private_key=None,
        sync_transaction=False,
        transaction_hash=None,
        user=None,
    ):
        private_key = (
            self.get_wallet_with_public_key(sender_address, "ETH").private_key
            if not private_key
            else private_key
        )
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")

        try:
            blockchain = Blockchain.objects.get(name="ETH")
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
            user=user or wallet.user,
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
        token_symbol="ETH",
        tx_type="withdrawal",
    ):
        return self._create_transaction(
            sender_address,
            recipient_address,
            amount,
            token_symbol,
            tx_type,
            sender_private_key,
        )


    @staticmethod
    def get_transferable_token_balance():
        WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
        return (
            WalletBalance.objects.select_related("wallet", "currency")
            .filter(
                wallet__is_active=True,
                wallet__blockchain__name="ETH",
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
                wallet__blockchain__name="ETH",
                wallet__private_key__isnull=False,
                currency__type="coin",
            )
            .annotate(min_withdraw_amount=F("currency__min_withdrawal_amount"))
            .filter(network_balance__gte=F("min_withdraw_amount"))
        )

    def get_transaction_detail_with_transaction_hash(self, transaction_hash):
        params = {
            "module": "proxy",
            "action": "eth_getTransactionByHash",
            "txhash": transaction_hash,
            "apikey": self.get_api_key(),
        }

        try:
            response = requests.get(self.get_base_url(), params=params)
            data = response.json()

            if "result" in data:
                transaction_details = data["result"]
                return transaction_details
            else:
                raise ValueError(f"Etherscan get transaction detail API error")

        except requests.exceptions.RequestException as e:
            raise ErrorResponse(f"Request failed: {str(e)}")

    def get_transaction_fee_with_transaction_hash(self, transaction_hash):
        transaction_detail = self.get_transaction_detail_with_transaction_hash(
            transaction_hash
        )

        gas_used_hex = transaction_detail.get("gas", "0x0")
        gas_price_hex = transaction_detail.get("gasPrice", "0x0")

        gas_used = int(gas_used_hex, 16)
        gas_price = int(gas_price_hex, 16)

        # Convert gas price from Wei to ETH
        gas_price_eth = gas_price / 10**18

        # Calculate transaction fee in ETH
        transaction_fee_eth = gas_used * gas_price_eth

        return transaction_fee_eth

    def get_transaction_nonce(self, wallet_address) -> int:

        params = {
            "module": "proxy",
            "action": "eth_getTransactionCount",
            "address": wallet_address,
            "tag": "latest",
            "apikey": self.get_api_key(),
        }

        try:
            response = requests.get(self.get_base_url(), params=params)

            response.raise_for_status()

            response_data = response.json()
            if "result" in response_data:
                nonce = int(response_data["result"], 16)
                return nonce
            else:
                raise ErrorResponse("Missing 'result' in the response JSON")

        except requests.RequestException as e:
            raise ErrorResponse(f"Request failed: {str(e)}")
        except ValueError as e:
            raise ErrorResponse(f"Failed to decode JSON response: {str(e)}")
        except Exception as e:
            raise ErrorResponse(f"An unexpected error occurred: {str(e)}")

    def get_token_contract(self, symbol):
        token = self.get_currency_with_symbol(symbol, self.blockchain_name.ETH.name)
        token_address = self.web3.to_checksum_address(token.token_address)
        return self.web3.eth.contract(token_address, abi=token.token_abi)

    def build_token_transaction_object(
        self, from_wallet: str, to_wallet: str, contract, amount, nonce
    ):
        precision = contract.functions.decimals().call()
        amount = int(amount * pow(10, precision))
        transaction = contract.functions.transfer(to_wallet, amount).build_transaction(
            {
                "chainId": 1,
                "nonce": nonce,
                "gas": 80000,
                "gasPrice": self.get_gas_price(),
            }
        )
        return transaction

    def build_transaction_object(
        self, from_account, to_account, nonce, amount, exact_amount=True
    ):
        gas_price_gwei = self.web3.from_wei(self.get_gas_price(), "gwei")
        if exact_amount:
            value = self.web3.to_wei(amount, "ether")
        else:
            value = self.web3.to_wei(
                (amount - self.get_fee_price_in_network_coin()), "ether"
            )

        transaction_dictionary = {
            "nonce": nonce,
            "from": from_account,
            "to": to_account,
            "value": value,
            "gasPrice": self.web3.to_wei(gas_price_gwei, "gwei"),
            "gas": 21000,  # Ethereum Coin gas limit
            "chainId": 1,
        }

        return transaction_dictionary

    def get_gas_price(self):

        params = {
            "module": "proxy",
            "action": "eth_gasPrice",
            "apikey": self.get_api_key(),
        }

        try:
            response = requests.get(self.get_base_url(), params=params)
            response.raise_for_status()

            response_data = response.json()
            if "result" in response_data:
                return int(response_data["result"], 16)
            else:
                raise ErrorResponse("Missing 'result' in the response JSON")

        except requests.RequestException as e:
            raise ErrorResponse(f"Request failed: {str(e)}")
        except ValueError as e:
            raise ErrorResponse(f"An unexpected error occurred: {str(e)}")
        except Exception as e:
            raise ErrorResponse(f"Failed to decode JSON response: {str(e)}")

    def sign_transaction(self, transaction, private_key):
        signed_tx = self.web3.eth.account.sign_transaction(transaction, private_key)
        return signed_tx

    def send_raw_transaction(self, signed_transaction):
        params = {
            "module": "proxy",
            "action": "eth_sendRawTransaction",
            "hex": signed_transaction,
            "apikey": self.get_api_key(),
        }

        try:
            response = requests.get(self.get_base_url(), params=params)
            response.raise_for_status()

            response_data = response.json()

            if "result" in response_data:
                return response_data["result"]
            else:
                raise ErrorResponse(f"Request failed: {str(response_data)}")
        except requests.RequestException as e:
            raise ErrorResponse(f"Request failed: {str(e)}")
        except json.JSONDecodeError as e:
            raise ErrorResponse(f"Failed to decode JSON response: {str(e)}")
        except Exception as e:
            raise ErrorResponse(f"An unexpected error occurred: {str(e)}")


    def health_check(self) -> bool:
        health_check_url = f"{self.get_base_url()}?module=proxy&action=eth_blockNumber&apikey={self.get_api_key()}"

        try:
            response = requests.get(health_check_url)
            response.raise_for_status()
            return response.status_code == 200
        except requests.RequestException as e:
            logging.error(f"Etherscan Health check failed: {e}")
            return False

    def get_token_balance(self, wallet_public_key, token):
        try:
            wallet_address = self.web3.to_checksum_address(wallet_public_key)
            contract = self.web3.eth.contract(
                address=token.token_address, abi=token.token_abi
            )

            # Get token balance
            balance = contract.functions.balanceOf(wallet_address).call()
            decimals = contract.functions.decimals().call()

            # Adjust balance based on the token's decimals
            balance = balance / (10**decimals)

            # token_url = (
            #     f"{self.get_base_url()}?module=account&action=tokenbalance&contractaddress={token_address}"
            #     f"&address={wallet_public_key}&tag=latest&apikey={self.get_api_key()}"
            # )

            # response = requests.get(token_url)
            # response.raise_for_status()

            # token_balance = int(response.json()["result"]) / 10**18
            return balance

        except requests.RequestException as e:
            raise ErrorResponse(f"Error in get_bep20_balance: {e}")
        except (KeyError, ValueError) as e:
            raise ErrorResponse(f"Error in extracting data for BEP20 balance: {e}")

    def get_coin_balance(self, wallet_public_key):
        try:
            account_address = self.web3.to_checksum_address(wallet_public_key)
            balance_wei = self.web3.eth.get_balance(account_address)
            balance_ether = self.web3.from_wei(balance_wei, "ether")
            return float(balance_ether)

        except requests.RequestException as e:
            raise ErrorResponse(f"Error in get_eth_balance: {e}")
        except (KeyError, ValueError) as e:
            raise ErrorResponse(f"Error in extracting data for ETH balance: {e}")

    def get_transaction_status_with_hash(self, transaction_hash: str) -> bool:
        url = f"{self.get_base_url()}?module=transaction&action=getstatus&txhash={transaction_hash}&apikey={self.get_api_key()}"

        try:
            response = requests.get(url)
            response.raise_for_status()

            data = response.json()

            if data["status"] == "1":
                result = data["result"]
                return bool(result.get("isError", False))
            else:
                raise ErrorResponse(f"Etherscan get transaction status API error")

        except requests.exceptions.RequestException as e:
            raise ErrorResponse(f"Request failed: {str(e)}")

    def get_fee_price_in_network_coin(self, token=False):
        gas_estimate = 21000
        if token:
            gas_estimate = 80100
        gas_price_in_gwei = self.get_gas_price() / 1e9

        fee = gas_price_in_gwei * gas_estimate
        fee_in_eth = fee / 1e9

        return fee_in_eth

    def create_wallet(self):
        pass

    def pay_token_transfer_fee_base_on_balance(
        self,
        recipient_address,
    ):
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        WalletBalance = apps.get_model(app_label="wallet", model_name="WalletBalance")
        recipient_wallet = Wallet.objects.get(
            public_key=recipient_address, blockchain__name="ETH"
        )
        fee_amount = self.get_fee_price_in_network_coin(token=True)
        balance = self.get_coin_balance(recipient_address)
        wallet_balance = WalletBalance.objects.get(
            wallet=recipient_wallet, currency__symbol="ETH"
        )
        if balance < fee_amount:
            transaction_hash = self.create_transaction(
                sender_address=self.ETH_FEE_WALLET["address"],
                recipient_address=recipient_address,
                amount=fee_amount,
                tx_type="network_fee",
                private_key=self.ETH_FEE_WALLET["private_key"],
            )
            transaction_data = {
                "transaction_hash": transaction_hash,
                "wallet_balance_id": wallet_balance.id,
            }
            Wallet.update_wallet_balance_with_data(transaction_data)
            return transaction_hash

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
            return batch_payload
        block_num = self.web3.eth.get_block_number()
        for block_number in range(block_num - 5, block_num):
            batch_payload.append(
                {
                    "jsonrpc": "2.0",
                    "method": "eth_getBlockByNumber",
                    "params": [hex(block_number), True],
                    "id": block_number,
                }
            )
        return batch_payload

    def fetch_missing_blocks_data(self, blocks):
        block_list = sorted(blocks)
        response_data = []
        for i in range(0, len(blocks), 100):
            chunk = block_list[i : i + 100]

            batch_payload = self.create_batch_request(chunk)
            response = requests.post(
                "https://ethereum-rpc.publicnode.com/", json=batch_payload
            )
            response_data.extend(response.json())
        return response_data

    def fetch_blocks_data(self):
        batch_payload = self.create_batch_request()
        response = requests.post(
            "https://ethereum-rpc.publicnode.com/", json=batch_payload
        )
        return response.json()

    def get_transaction_currency_amount(
        self, blockchain, tx, wallet_addresses, transaction_hashes
    ):
        if (
            int(tx["value"], 16) > 0
            and tx["to"] in wallet_addresses
            or tx["from"] in wallet_addresses
            or tx["hash"] in transaction_hashes
        ):
            Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
            currency = Currency.objects.get(blockchain=blockchain, symbol="ETH")
            amount = self.web3.from_wei(int(tx["value"], 16), "ether")
            try:
                wallet = Wallet.objects.get(
                    public_key__iexact=tx["to"], blockchain=blockchain
                )
            except:
                wallet = None
            return currency, amount, wallet

        # Check for token transfer
        if (
            tx["input"][:10] == "0xa9059cbb"
        ):  # Method ID for `transfer(address,uint256)`
            try:
                currency = Currency.objects.get(
                    blockchain=blockchain, token_address=tx["to"]
                )
                contract = self.web3.eth.contract(abi=currency.token_abi)

            except:
                return None, None, None
            try:
                _, func_params = contract.decode_function_input(tx["input"])
                to_address = func_params["_to"]
                from_address = tx["from"]
            except Exception:
                return None, None, None

            if (
                to_address not in wallet_addresses
                or from_address not in wallet_addresses
            ):
                return None, None, None
            try:

                currency = Currency.objects.get(
                    blockchain=blockchain, token_address=tx["to"]
                )
                token_contract = self.web3.eth.contract(
                    address=self.web3.to_checksum_address(tx["to"]),
                    abi=currency.token_abi,
                )
                decimals = token_contract.functions.decimals().call()
                token_value = func_params["_value"] / (10**decimals)
                try:
                    wallet = Wallet.objects.get(
                        public_key__iexact=to_address, blockchain=blockchain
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
        Transaction = apps.get_model(app_label="wallet", model_name="Transaction")
        blockchain = Blockchain.objects.get(name="ETH")
        wallet_list = Wallet.objects.filter(blockchain=blockchain).values_list(
            "public_key", flat=True
        )
        exist_transactions = Transaction.objects.filter(
            blockchain=blockchain, status="waiting"
        ).values_list("transaction_hash", flat=True)
        wallet_list = [string.lower() for string in wallet_list]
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
                        transaction_hash=tx["hash"]
                    ).exists():
                        transactions_to_create.append(
                            Transaction(
                                currency=currency,
                                blockchain=blockchain,
                                wallet=wallet,
                                user=wallet.user,
                                transaction_hash=tx["hash"],
                                value=amount,
                                type="deposit",
                                status="success",
                                external_wallet=tx["from"],
                            )
                        )
                    else:
                        tx_status = self.web3.eth.get_transaction_receipt(tx["hash"])
                        if tx_status:
                            if tx_status["status"] == 1:
                                tx_status = "success"
                            else:
                                tx_status = "failed"
                        else:
                            tx_status = "failed"
                        transactions_to_update.append(tx["hash"])

        try:
            if transactions_to_create:
                Transaction.objects.bulk_create(transactions_to_create)
            if transactions_to_update:
                Transaction.objects.filter(
                    transaction_hash__in=transactions_to_update
                ).update(status=tx_status)
            if block_histories_to_create:
                BlockHistory.objects.bulk_create(block_histories_to_create)
        except IntegrityError:
            pass

    def create_balance_collector_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="ETH",
    ):
        nonce = self.get_transaction_nonce(sender_address)
        if token_symbol != "ETH":
            contract = self.get_token_contract(token_symbol)
            self.pay_token_transfer_fee_base_on_balance(sender_address)
            transaction_dict = self.build_token_transaction_object(
                sender_address, recipient_address, contract, amount, nonce
            )
        else:
            transaction_dict = self.build_transaction_object(
                sender_address, recipient_address, nonce, amount, exact_amount=False
            )

        private_key = self.get_wallet_with_public_key(sender_address, "ETH").private_key

        signed_transaction = self.sign_transaction(transaction_dict, private_key)
        transaction_hash = self.send_raw_transaction(
            signed_transaction.rawTransaction.hex()
        )
        return transaction_hash

    def pay_withdraw_fee(self, recipient_address, token=True):
        Wallet = apps.get_model(app_label="wallet", model_name="Wallet")
        wallet = Wallet.objects.get(
            public_key=recipient_address, blockchain__name="ETH"
        )
        if wallet.admin_wallet:
            return None
        fee_amount = self.get_fee_price_in_network_coin(token=token)
        transaction_hash = self._create_withdraw_transaction(
            sender_address=self.ETH_FEE_WALLET["address"],
            recipient_address=recipient_address,
            amount=fee_amount,
        )
        self.create_transaction(
            self.ETH_FEE_WALLET["address"],
            recipient_address,
            fee_amount,
            tx_type="network_fee",
            transaction_hash=transaction_hash,
        )
        return transaction_hash

    def _create_transaction(
        self,
        sender_address,
        recipient_address,
        amount,
        token_symbol="ETH",
        tx_type="withdrawal",
    ):
        try:
            if tx_type == "balance_collector":
                return self.create_balance_collector_transaction(
                    sender_address, recipient_address, amount, token_symbol
                )
            nonce = self.get_transaction_nonce(sender_address)
            if token_symbol != "ETH":
                contract = self.get_token_contract(token_symbol)
                # self.pay_withdraw_fee(sender_address)
                transaction_dict = self.build_token_transaction_object(
                    sender_address, recipient_address, contract, amount, nonce
                )
            else:
                # eth_balance = self.get_eth_balance(sender_address)
                # if eth_balance <= 0:
                #     raise ValueError("ETH balance is zero.")

                if tx_type == "balance_collector":
                    transaction_dict = self.build_transaction_object(
                        sender_address,
                        recipient_address,
                        nonce,
                        amount_to_send,
                        exact_amount=False,
                    )
                else:
                    amount_to_send = amount
                    transaction_dict = self.build_transaction_object(
                        sender_address,
                        recipient_address,
                        nonce,
                        amount_to_send,
                    )

                # self.pay_withdraw_fee(sender_address, token=False)
                transaction_dict = self.build_transaction_object(
                    sender_address,
                    recipient_address,
                    nonce,
                    amount,
                )

            private_key = os.environ.get("ETH_SMALL_WITHDRAWAL_PRIVATE_KEY")
            signed_transaction = self.sign_transaction(transaction_dict, private_key)
            transaction_hash = self.send_raw_transaction(
                signed_transaction.rawTransaction.hex()
            )
            return True, transaction_hash

        except Exception as e:
            return False, e
