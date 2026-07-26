class RecentPerformance:
    def __init__(self, Type: str, Company: str, Market: str):
        self.Type = Type
        self.Company = Company
        self.Market = Market
    def encode(self):
        return self.__dict__
    
class InstitutionalTrading:
    def __init__(self, Date: str, ForeignInvestors: str, InvestmentTrust: str, Dealer: str):
        self.Date = Date
        self.ForeignInvestors = ForeignInvestors # 外資
        self.InvestmentTrust = InvestmentTrust   # 投信
        self.Dealer = Dealer                     # 自營商
    def encode(self):
        return self.__dict__