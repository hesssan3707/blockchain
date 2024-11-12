from provider.models import Provider
from provider.nodes.third_party_provider_factory import ThirdPartyProviderFactory
from provider.enums import BlockchainName
from provider.exceptions import ProviderNotFoundException


class ProviderFounderService:
    def __init__(self):
        self.provider = Provider
        self.provider_service = ThirdPartyProviderFactory()

    def choose_worthiest_provider(self, blockchain_name):

        worthiest_provider = self.right_provider_policy(blockchain_name)

        if worthiest_provider is not None:
            return self.provider_service.create_third_party_service(
                provider_name=worthiest_provider
            )
        raise ProviderNotFoundException(blockchain_name)

    def right_provider_policy(self, blockchain_name):

        providers = self.provider.objects.filter(
            blockchain_name__in=[blockchain_name, BlockchainName.ALL.name]
        )
        if providers:
            best_provider = max(
                providers, key=lambda provider: provider.worthy, default=None
            )
            return best_provider.name
        return None
