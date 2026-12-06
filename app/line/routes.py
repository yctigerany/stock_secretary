import hmac
import re
import threading

from flask import Blueprint, abort, json, request
from linebot.v3.exceptions import InvalidSignatureError
from linebot.v3.webhooks import MessageEvent, TextMessageContent

from app.config import NOTIFY_TOKEN
from app.db import get_conn
from app.line import client, market
from app.line.client import handler

line_bp = Blueprint('line', __name__)
JSON_HEADERS = {'Content-Type': 'application/json; charset=utf-8'}


def _is_enabled(kind: str) -> bool:
    with get_conn() as conn:
        row = conn.execute("SELECT enabled FROM notify_settings WHERE name = %s", (kind,)).fetchone()
    return row is None or row[0]


#region 定時通知(由工作排程器呼叫)
# 加?dry_run=1只回傳Flex JSON、不送出，可貼到LINE Flex Message Simulator預覽
@line_bp.route('/notify/<kind>', methods=['GET', 'POST'])
def notify(kind: str):
    if kind not in market.BUILDERS:
        abort(404)
    token = request.headers.get('X-Notify-Token') or request.args.get('token', '')
    if not NOTIFY_TOKEN or not hmac.compare_digest(token, NOTIFY_TOKEN):
        abort(403)

    alt_text, build = market.BUILDERS[kind]
    container = build()
    if request.args.get('dry_run'):
        return json.dumps(container, ensure_ascii=False, indent=2), 200, JSON_HEADERS
    if not _is_enabled(kind):
        return json.dumps({'sent': False, 'reason': f'{kind} 已在notify_settings關閉'}, ensure_ascii=False), 200, JSON_HEADERS

    client.broadcast(client.flex_message(alt_text, container))
    return json.dumps({'sent': True, 'kind': kind}, ensure_ascii=False), 200, JSON_HEADERS
#endregion


#region Webhook：使用者傳訊息給機器人
@line_bp.route('/callback', methods=['POST'])
def callback():
    signature = request.headers.get('X-Line-Signature', '')
    body = request.get_data(as_text=True)
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)
    return 'OK'


COMMANDS = {'盤前': 'pre_market_tw', '盤後': 'post_market_tw', '美股': 'post_market_us'}
ASK_PREFIX = re.compile(r'^(問|[?？])\s*')
HELP = '可以這樣用：\n・盤前／盤後／美股：查看最新整理\n・問 台積電2024年的匯率風險：查詢年報'

# LINE不支援Markdown: 拿掉粗體符號，條列改成「・」
def _plain(markdown: str) -> str:
    s = re.sub(r'\*\*(.+?)\*\*', r'\1', markdown)
    return re.sub(r'^\s*[*-]\s+', '・', s, flags=re.M)

# 年報問答要幾十秒，超過回覆權杖的時效，所以在背景執行，完成後用push送回
def _answer_and_push(to: str, question: str):
    from app.rag.qa import ask
    try:
        r = ask(question)
        sources = '\n'.join(f"[{s['no']}] {s['company']} {s['fiscal_year']} {s['section'] or ''} "
                            f"p.{s['pages'][0]}" + (f"-{s['pages'][1]}" if s['pages'][1] != s['pages'][0] else '')
                            for s in r['sources'])
        client.push(to, client.text_message(_plain(r['answer']) + (f'\n\n資料來源：\n{sources}' if sources else '')))
    except Exception as e:
        print(f'[line] 問答失敗：{e}')
        client.push(to, client.text_message('抱歉，查詢時發生錯誤，請稍後再試。'))


@handler.add(MessageEvent, message=TextMessageContent)
def handle_text(event: MessageEvent):
    text = event.message.text.strip()
    src = event.source
    to = getattr(src, 'group_id', None) or getattr(src, 'room_id', None) or src.user_id

    if text in COMMANDS:
        alt_text, build = market.BUILDERS[COMMANDS[text]]
        client.reply(event.reply_token, client.flex_message(alt_text, build()))
    elif m := ASK_PREFIX.match(text):
        question = text[m.end():].strip()
        if not question:
            client.reply(event.reply_token, client.text_message(HELP))
            return
        client.reply(event.reply_token, client.text_message('收到，正在查年報，大約需要一分鐘…'))
        threading.Thread(target=_answer_and_push, args=(to, question), daemon=True).start()
    elif text in ('說明', 'help', '?'):
        client.reply(event.reply_token, client.text_message(HELP))
#endregion
