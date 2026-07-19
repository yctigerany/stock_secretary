from bs4 import BeautifulSoup
from flask import json
import requests

from app.models import RecentPerformance

header = { 
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36' 
}

#region 個股近期表現
def recent_performance(code: str) -> list:
    code = str(code).strip()
    recentPerformance = []
    r = requests.get(f'https://histock.tw/stock/{code}', headers=header, timeout=10)
    soup = BeautifulSoup(r.content, "lxml")
    div = soup.find('div', { 'id': 'LBlock_3' })
    table = div.find('table', { 'class': 'tb-stock tbPerform' })
    count = 0
    tr = table.find_all('tr')
    for t in tr:
        if count == 0:
            count = count + 1
            continue
        type = t.find('th').text
        td = t.find_all('td')
        company = td[0].text.replace("\n", "")
        market = td[1].text.replace("\n", "")
        recentPerformance.append({
            "Type": type,
            "Company": company,
            "Market": market
        })
    return recentPerformance
#endregion