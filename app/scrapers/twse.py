import requests

#region 股利政策
def get_dividend_policy():
    try:
        r = requests.get('https://openapi.twse.com.tw/v1/exchangeReport/TWT48U_ALL', timeout=10)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print(e)
        return []
#endregion