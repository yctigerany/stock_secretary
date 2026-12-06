import requests
from bs4 import BeautifulSoup

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'}
r = requests.get('https://tw.stock.yahoo.com/rank/volume?exchange=ALL', headers=HEADERS, timeout=10)
soup = BeautifulSoup(r.content, 'lxml')

with open('yahoo_rank.txt', 'w', encoding='utf-8') as f:
    f.write(f'HTTP {r.status_code}，網頁長度 {len(r.content)}\n')
    wrapper = soup.find('div', class_='table-body-wrapper')
    f.write(f'找到 table-body-wrapper：{wrapper is not None}\n')
    if wrapper:
        items = wrapper.find_all('li')
        f.write(f'li 數量：{len(items)}\n\n')
        for li in items[:2]:                      # 只看前兩列
            f.write(li.prettify()[:4000] + '\n' + '=' * 60 + '\n')
    else:
        # 找不到外框時，看看頁面上有哪些連到 /quote/ 的連結
        for a in soup.find_all('a', href=True)[:300]:
            if '/quote/' in a['href']:
                f.write(f"{a['href']}  |  {a.get_text(' ', strip=True)[:60]}\n")

print('已寫入 yahoo_rank.txt')