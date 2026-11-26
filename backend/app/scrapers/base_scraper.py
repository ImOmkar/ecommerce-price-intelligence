from abc import ABC, abstractmethod


class BaseScraper(ABC):

    def __init__(self, retailer):
        self.retailer = retailer

    @abstractmethod
    def search(self, model, storage_gb=None, colour=None):
        """
        Search products from the retailer.

        Returns a list of normalized product dictionaries.
        """
        raise NotImplementedError

    def get_retailer_name(self):
        return self.retailer.name
