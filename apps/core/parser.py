import re
import asyncio
from lxml import html
from typing import List, Dict, Any, Optional, Tuple
from .http_client import HTTPClient

def clean_emoji(text: str) -> str:
    emoji_pattern = re.compile("["
        u"\U0001F600-\U0001F64F"
        u"\U0001F300-\U0001F5FF"
        u"\U0001F680-\U0001F6FF"
        u"\U0001F1E0-\U0001F1FF"
        u"\U00002702-\U000027B0"
        u"\U000024C2-\U0001F251"
        "]+", flags=re.UNICODE)
    return emoji_pattern.sub(r'', text).strip()

def truncate_on_word(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    truncated = text[:max_len]
    last_space = truncated.rfind(' ')
    if last_space > 0:
        truncated = truncated[:last_space]
    return truncated.strip() + '...'

def split_title_description(raw_text: str) -> Tuple[str, str]:
    pattern = re.compile(r'(\n)|([.!?](\s+|$))', re.IGNORECASE)
    match = pattern.search(raw_text)
    if match:
        title = raw_text[:match.start()].strip()
        description = raw_text[match.end():].strip()
    else:
        title = raw_text.strip()
        description = ''
    if title and not re.search(r'[.!?]$', title):
        title += '.'
    return title, description

def remove_hashtags(text: str) -> str:
    """Удаляет все хэштеги из текста."""
    return re.sub(r'#\S+', '', text).strip()

def extract_hashtags(text: str) -> str:
    """Извлекает хэштеги и возвращает строкой через пробел."""
    hashtags = re.findall(r'#\S+', text)
    return ' '.join(hashtags)

def build_description(original_description: str, hashtags: str, remove_emoji: bool, call_to_action: str, max_total=480) -> str:
    # Удаляем хэштеги из описания
    desc_without_hashtags = remove_hashtags(original_description)
    if remove_emoji:
        desc_without_hashtags = clean_emoji(desc_without_hashtags)
        hashtags = clean_emoji(hashtags)
    call_part = call_to_action + ' ' if call_to_action else ''
    hashtags_part = hashtags if hashtags else ''
    reserved_len = len(call_part) + len(hashtags_part)
    available = max_total - reserved_len if reserved_len <= max_total else 0
    if len(desc_without_hashtags) > available:
        desc_cut = truncate_on_word(desc_without_hashtags, available)
    else:
        desc_cut = desc_without_hashtags
    result = desc_cut
    if desc_cut and call_part:
        result += ' '
    result += call_part + hashtags_part
    # Очистка от возможных оставшихся хэштегов
    result = remove_hashtags(result)
    return result.strip()

class TelegramParser:
    def __init__(self, proxy: Optional[str] = None):
        self.client = HTTPClient(proxy=proxy)

    def extract_text_with_newlines(self, element):
        result = []
        for node in element.iterdescendants():
            if node.tag == 'br':
                result.append('\n')
            elif node.text:
                result.append(node.text)
            if node.tail:
                result.append(node.tail)
        if element.text:
            result.insert(0, element.text)
        return ''.join(result)

    async def parse_channel_page(self, username: str, before: str = None,
                                  remove_emoji: bool = True,
                                  call_to_action: str = None) -> List[Dict[str, Any]]:
        url = f"https://t.me/s/{username}"
        if before:
            url += f"?before={before}"
        html_content = await self.client.get(url)
        if not html_content:
            return []
        tree = html.fromstring(html_content)
        messages = tree.xpath('//div[@data-post]')
        posts = []
        for msg in messages:
            data_post = msg.get('data-post', '')
            if not data_post:
                continue
            text_div = msg.xpath('.//div[contains(@class, "tgme_widget_message_text")]')
            if not text_div:
                raw_text = ''
            else:
                raw_text = self.extract_text_with_newlines(text_div[0])
            title, description = split_title_description(raw_text)
            hashtags = extract_hashtags(raw_text)
            if remove_emoji:
                title = clean_emoji(title)
            title = truncate_on_word(title, 90)
            description = build_description(description, hashtags, remove_emoji, call_to_action, max_total=480)
            time_elem = msg.xpath('.//time/@datetime')
            created_at = time_elem[0] if time_elem else None
            post_link = f"https://t.me/{data_post}"
            media_url, media_type, thumbnail_url = None, 'none', None
            video_elem = msg.xpath('.//video/@src')
            if video_elem:
                media_url = video_elem[0]
                media_type = 'video'
                thumb_elem = msg.xpath('.//i[contains(@class, "tgme_widget_message_video_thumb")]/@style')
                if thumb_elem:
                    match = re.search(r'url\([\'"](.+?)[\'"]\)', thumb_elem[0])
                    if match:
                        thumbnail_url = match.group(1)
            else:
                style_elem = msg.xpath('.//*[contains(@class, "tgme_widget_message_photo_wrap")]/@style')
                if style_elem:
                    match = re.search(r'background-image:url\([\'"](.+?)[\'"]\)', style_elem[0])
                    if match:
                        media_url = match.group(1)
                        media_type = 'image'
                if not media_url:
                    img_elem = msg.xpath('.//img[contains(@class, "tgme_widget_message_photo")]/@src')
                    if img_elem:
                        media_url = img_elem[0]
                        media_type = 'image'
            if media_type != 'none':
                posts.append({
                    'telegram_post_id': data_post.replace('/', '_'),
                    'title': title,
                    'text': description,
                    'post_link': post_link,
                    'hashtags': hashtags,
                    'created_at': created_at,
                    'media_url': media_url,
                    'media_type': media_type,
                    'thumbnail_url': thumbnail_url,
                })
        return posts
