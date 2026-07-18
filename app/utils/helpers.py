
## 民國轉西元
def roc_to_ce(date: str) -> str:
    date = date.replace(date[0:3], str(int(date[0:3]) + 1911))
    return date