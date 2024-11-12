class ProviderNotFoundException(Exception):
    def __init__(self, blockchain_name):
        self.message = f"Worthy Provider For {blockchain_name} Blockchain Not Found"
        super().__init__(self.message)
