class RecentPerformance:
    def __init__(self, Type: str, Company: str, Market: str):
        self.Type = Type
        self.Company = Company
        self.Market = Market
    def encode(self):
        return self.__init__