import datetime

UP, DOWN, FLAT, LABEL = '#FF333A', '#00AB5E', '#111111', '#555555'


def trend_color(direction: str | float | None) -> str:
    """direction 可以是 'up'/'down'、▲/▼ 字串，或正負數字"""
    if isinstance(direction, (int, float)):
        return UP if direction > 0 else DOWN if direction < 0 else FLAT
    d = str(direction or '')
    return UP if ('up' in d or '▲' in d or d.startswith('+')) else DOWN if ('down' in d or '▼' in d or d.startswith('-')) else FLAT


def arrow(direction) -> str:
    c = trend_color(direction)
    return '▲' if c == UP else '▼' if c == DOWN else ''


def text(value: str, **kw) -> dict:
    return {'type': 'text', 'text': str(value) if str(value) else '-', 'size': 'sm', **kw}


def separator(margin: str = 'md') -> dict:
    return {'type': 'separator', 'margin': margin}


def row(label: str, value: str = '', color: str = FLAT, bold: bool = False) -> dict:
    left = text(label, color=LABEL, flex=0, **({'weight': 'bold'} if bold else {}))
    contents = [left] if not value else [left, text(value, color=color, align='end', wrap=True)]
    return {'type': 'box', 'layout': 'horizontal', 'contents': contents}


def two_columns(left: str, right: str, left_color: str = LABEL, right_color: str = LABEL, bold=False) -> dict:
    w = {'weight': 'bold'} if bold else {}
    return {'type': 'box', 'layout': 'horizontal', 'contents': [
        text(left, color=left_color, **w), text(right, color=right_color, align='end', **w)]}


def bubble(title: str, rows: list[dict], subtitle: str = '供股民做投資參考') -> dict:
    return {
        'type': 'bubble',
        'body': {'type': 'box', 'layout': 'vertical', 'contents': [
            text(str(datetime.date.today()), weight='bold', color='#1DB446'),
            text(title, weight='bold', size='lg', margin='sm'),
            text(subtitle, size='xs', color='#aaaaaa', wrap=True),
            separator(),
            {'type': 'box', 'layout': 'vertical', 'margin': 'xxl', 'spacing': 'sm', 'contents': rows},
        ]},
        'styles': {'footer': {'separator': True}},
    }
