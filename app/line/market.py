"""
盤前、盤後通知的資料抓取與 Flex 組裝。
每個區塊各自 try/except：某個網站改版或連不上，只有那一區顯示「暫時無法取得」，整則通知照樣送出。
"""
import json
import re

import requests
from bs4 import BeautifulSoup

from app.line import flex

HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36'}
US_WATCHLIST = ['NVDA', 'AAPL', 'TSM', 'AMD', 'MU']


def _soup(url: str, encoding: str | None = None) -> BeautifulSoup:
    """一律把原始位元組交給 BeautifulSoup 自動判斷編碼（HiStock 已不是 Big5，強制 Big5 會變亂碼）。
    encoding 參數保留給舊呼叫端相容，已不使用。"""
    r = requests.get(url, headers=HEADERS, timeout=10)
    r.raise_for_status()
    return BeautifulSoup(r.content, 'lxml')


def _direction(tag) -> str:
    """Yahoo 用 class 名稱 $c-trend-up / $c-trend-down 表示漲跌；取一列裡最先出現的那個"""
    s = str(tag)
    up, down = s.find('trend-up'), s.find('trend-down')
    if up < 0 and down < 0:
        return ''
    if down < 0 or (0 <= up < down):
        return 'up'
    return 'down'


def _t(tag) -> str:
    return tag.get_text(strip=True)

# 包住一個區塊: 成功回傳該區的列，失敗回傳一列提示
def _section(title: str, build) -> list[dict]:
    try:
        return build()
    except Exception as e:
        print(f'[line] {title} 取得失敗：{e}')
        return [flex.row(title, '暫時無法取得', flex.LABEL)]


#region 各資料來源
# Yahoo 股市首頁的國際指數
def yahoo_indices() -> list[tuple[str, str, str, str]]:
    soup = _soup('https://tw.stock.yahoo.com/markets')
    links = soup.find('div', class_='market-chart').find_all('div')[1].find_all('a')
    result = []
    for a in links:
        spans = a.find_all('span')
        if len(spans) < 3:
            continue
        direction = 'up' if '$c-trend-up' in str(spans[1]) else 'down' if '$c-trend-down' in str(spans[1]) else ''
        result.append((_t(spans[0]), _t(spans[1]), _t(spans[2]), direction))
    return result


def usd_twd() -> tuple[str, str, str]:
    soup = _soup('https://tw.stock.yahoo.com/quote/USDTWD=X')
    spans = soup.find('div', class_='D(f) Fld(c) Ai(fs)').find_all('span')
    direction = 'up' if '$c-trend-up' in str(spans[4]) else 'down' if '$c-trend-down' in str(spans[4]) else ''
    return _t(spans[0]), _t(spans[4]), direction

# HiStock台指選擇權三大法人未平倉
def histock_option_oi() -> list:
    soup = _soup('https://histock.tw/stock/optionthree.aspx', 'big5')
    return soup.find('div', id='CPHB1_pnlTabl1').find_all('tr')[2].find_all('td')

# HiStock三大法人台指期、台指選交易口數
def histock_futures() -> tuple[list, list]:
    tables = _soup('https://histock.tw/futures/mainfutures.aspx', 'big5').find_all('table')
    return tables[1].find_all('tr')[2].find_all('td'), tables[2].find_all('tr')[2].find_all('td')

# Yahoo股市排行榜(成交量、成交值)
def yahoo_rank(url: str, limit: int = 5) -> list[tuple[str, str]]:
    rows = _soup(url).find('div', class_='table-body-wrapper').find('ul').find_all('li')
    result = []
    for li in rows:
        # 連到 /quote/ 的 <a> 是蓋住整格的透明層（裡面是空的）；股名、代號在它同一層的
        # <div class="… Ell">、<span class="… Ell">。不依賴「第幾個 div」，版面調整比較不會壞
        a = li.find('a', href=re.compile(r'/quote/'))
        if a is None:
            continue
        name_tag = a.parent.find('div', class_='Ell')
        name = _t(name_tag) if name_tag else ''
        if name:
            result.append((name, _direction(li)))
        if len(result) == limit:
            break
    return result


def volume_rank(limit: int = 5) -> list[tuple[str, str]]:
    return yahoo_rank('https://tw.stock.yahoo.com/rank/volume?exchange=ALL', limit)


def turnover_rank(limit: int = 5) -> list[tuple[str, str]]:
    return yahoo_rank('https://tw.stock.yahoo.com/rank/turnover', limit)

# HiStock熱門零股
def oddlot(limit: int = 5) -> list[tuple[str, str]]:
    trs = _soup('https://histock.tw/stock/oddlot.aspx').find('table', id='CPHB1_ctl00_g1').find_all('tr')[1:limit + 1]
    return [(_t(tr.find_all('td')[1]), _t(tr.find_all('td')[2])) for tr in trs]

# 美股收盤價
def us_quotes(codes: list[str] = US_WATCHLIST) -> list[tuple[str, float, float]]:
    import yfinance as yf
    result = []
    for code in codes:
        info = yf.Ticker(code).fast_info
        price, prev = float(info.last_price), float(info.previous_close)
        result.append((code, price, price - prev))
    return result
#endregion

def _num(s: str) -> float:
    try:
        return float(s.replace(',', ''))
    except ValueError:
        return 0.0


def _index_rows(limit: int) -> list[dict]:
    return [flex.row(name, f'{price}({flex.arrow(d)}{chg})', flex.trend_color(d))
            for name, price, chg, d in yahoo_indices()[:limit]]


#region 台股盤前
def pre_market_tw() -> dict:
    def taiex_and_oi():
        td = histock_option_oi()
        return [
            flex.row('台股', f'{_t(td[1])}({_t(td[2])} {_t(td[3])})', flex.trend_color(_t(td[3]))),
            flex.row('台指選未平倉口數', bold=True),
            flex.row('．外資', f'{_t(td[8])}({_t(td[9])})'),
            flex.row('．投信', f'{_t(td[10])}({_t(td[11])})'),
            flex.row('．自營', f'{_t(td[12])}({_t(td[13])})'),
        ]

    def twd():
        price, chg, d = usd_twd()
        return [flex.row('台幣', f'{price} {chg}', flex.trend_color(d))]

    rows = (_section('台股與未平倉', taiex_and_oi) + _section('台幣', twd)
            + [flex.separator()] + _section('國際指數', lambda: _index_rows(6)))
    return flex.bubble('台股盤前重點資訊整理', rows)
#endregion


#region 台股盤後
def post_market_tw() -> dict:
    def futures():
        fut, opt = histock_futures()
        rows = [flex.row('台股', f'{_t(fut[1])}({_t(fut[2])}{_t(fut[3])})', flex.trend_color(_t(fut[3])), bold=True)]
        for title, td in (('台指期（交易口數）', fut), ('台指選（交易口數）', opt)):
            rows.append(flex.row(title, bold=True))
            for label, i in (('．外資', 4), ('．投信', 5), ('．自營', 6)):
                rows.append(flex.row(label, _t(td[i]), flex.trend_color(_num(_t(td[i])))))
        return rows

    def ranks():
        vol, amt = volume_rank(), turnover_rank()
        if not vol and not amt:
            raise ValueError('排行榜解析不到任何股票，Yahoo 版面可能又改了')
        rows = [flex.separator(), flex.two_columns('成交量排行', '成交值排行', bold=True)]
        for i in range(max(len(vol), len(amt))):
            (vn, vd), (an, ad) = (vol[i] if i < len(vol) else ('', '')), (amt[i] if i < len(amt) else ('', ''))
            rows.append(flex.two_columns(vn or ' ', an or ' ', flex.trend_color(vd), flex.trend_color(ad)))
        return rows

    def odd_lots():
        return [flex.separator(), flex.row('熱門零股排名', bold=True)] + \
               [flex.row(f'{i}. {name}（{code}）') for i, (code, name) in enumerate(oddlot(), 1)]

    rows = _section('三大法人期貨', futures) + _section('成交量／成交值排行', ranks) + _section('熱門零股', odd_lots)
    return flex.bubble('台股盤後重點資訊整理', rows)
#endregion


#region 美股盤後
def post_market_us() -> dict:
    def watchlist():
        return [flex.row(code, f'{price:,.2f}({flex.arrow(chg)}{abs(chg):,.2f})', flex.trend_color(chg))
                for code, price, chg in us_quotes()]

    rows = _section('美股指數', lambda: _index_rows(4)) + [flex.separator()] + _section('觀察清單', watchlist)
    return flex.bubble('美股盤後重點資訊整理', rows)
#endregion


BUILDERS = {
    'pre_market_tw': ('台股盤前通知', pre_market_tw),
    'post_market_tw': ('台股盤後通知', post_market_tw),
    'post_market_us': ('美股盤後通知', post_market_us),
}
