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

# 八大官股銀行合計買超排名
class Broker8:
    def __init__(self, Name: str, Tcb: str, Land: str, Bot: str, Tbb: str, Chb: str, First: str, Mega: str, Hncb: str):
        self.Name = Name
        self.Tcb = Tcb      # 合庫
        self.Land = Land    # 土銀
        self.Bot = Bot      # 台銀
        self.Tbb = Tbb      # 台企銀
        self.Chb = Chb      # 彰銀
        self.First = First  # 第一
        self.Mega = Mega    # 兆豐
        self.Hncb = Hncb    # 華南永昌
    def encode(self):
        return self.__dict__