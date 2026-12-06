import json

from linebot.v3 import WebhookHandler
from linebot.v3.messaging import (
    ApiClient, BroadcastRequest, Configuration, FlexContainer, FlexMessage,
    MessagingApi, PushMessageRequest, ReplyMessageRequest, TextMessage,
)

from app.config import LINE_CHANNEL_ACCESS_TOKEN, LINE_CHANNEL_SECRET

configuration = Configuration(access_token=LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

TEXT_LIMIT = 5000   # LINE 單則文字訊息上限


def flex_message(alt_text: str, container: dict) -> FlexMessage:
    return FlexMessage(alt_text=alt_text, contents=FlexContainer.from_json(json.dumps(container, ensure_ascii=False)))


def text_message(text: str) -> TextMessage:
    return TextMessage(text=text if len(text) <= TEXT_LIMIT else text[:TEXT_LIMIT - 20] + '\n…（內容過長已截斷）')


def broadcast(*messages):
    with ApiClient(configuration) as api:
        MessagingApi(api).broadcast(BroadcastRequest(messages=list(messages)))


def reply(reply_token: str, *messages):
    with ApiClient(configuration) as api:
        MessagingApi(api).reply_message(ReplyMessageRequest(reply_token=reply_token, messages=list(messages)))


def push(to: str, *messages):
    with ApiClient(configuration) as api:
        MessagingApi(api).push_message(PushMessageRequest(to=to, messages=list(messages)))
