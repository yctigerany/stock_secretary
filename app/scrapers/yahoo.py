from bs4 import BeautifulSoup
import requests

from app.models import InstitutionalTrading

header = { 
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36' 
}

def institutional_trading():
    source = requests.get(f"https://tw.stock.yahoo.com/institutional-trading", headers=header)
    soup = BeautifulSoup(source.content, "lxml")
    div = soup.find_all('div', { 'class': 'table-body-wrapper' })
    
    li = div[2].find_all('li')
    arr = []
    for l in li[0: 10]:
        dv = l.find_all('div')
        obj = InstitutionalTrading(dv[1].text, dv[3].text, dv[4].text, dv[5].text)
        arr.append(obj.encode())
    return arr