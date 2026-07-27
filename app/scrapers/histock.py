from bs4 import BeautifulSoup
from flask import json
import requests

from app.models import Broker8, RecentPerformance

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

#region 八大官股銀行合計買超排名
def broker8buy():
    source = requests.get("https://histock.tw/stock/broker8.aspx")
    soup = BeautifulSoup(source.content, "lxml")
    ul = soup.find('ul', { 'class': 'stock-list' })
    li = ul.find_all('li')[0:10]
    arr = []
    for l in li:
        span = l.find_all('span')
        arr.append(Broker8(span[2].text.strip(), span[3].text, span[4].text, span[5].text, span[6].text, span[7].text, span[8].text, span[9].text, span[10].text))
    return arr

#endregion

#region 八大官股銀行合計賣超排名
def broker8buy():
    source = requests.get("https://histock.tw/stock/broker8.aspx")
    soup = BeautifulSoup(source.content, "lxml")
    ul = soup.find('ul', { 'class': 'stock-list' })
    li = ul.find_all('li')[0:10]
    arr = []
    for l in li:
        span = l.find_all('span')
        arr.append(Broker8(span[2].text.strip(), span[3].text, span[4].text, span[5].text, span[6].text, span[7].text, span[8].text, span[9].text, span[10].text))
    return arr

#endregion

#region 八大官股銀行合計賣超排名
def broker8sell():
    source = requests.get("https://histock.tw/stock/broker8.aspx")
    soup = BeautifulSoup(source.content, "lxml")
    ul = soup.find_all('ul', { 'class': 'stock-list' })[1]
    li = ul.find_all('li')[0:10]
    arr = []
    for l in li:
        span = l.find_all('span')
        obj = Broker8(span[2].text.strip(), span[3].text, span[4].text, span[5].text, span[6].text, span[7].text, span[8].text, span[9].text, span[10].text)
        arr.append(obj.encode())
    return arr
#endregion