import csv
import os
import re
from datetime import datetime
from django.conf import settings

def clean_text(text):
    if not text:
        return ''
    # Заменяем все переносы строк и табуляции на пробелы
    text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    # Сжимаем множественные пробелы в один
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def generate_csv(posts, board_name: str, output_dir: str = None) -> str:
    if output_dir is None:
        output_dir = getattr(settings, 'CSV_DIR', 'media/tgpe-csv')
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    safe_board = board_name.replace(' ', '_').replace('/', '_')[:50]
    filename = f"pinterest_{safe_board}_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)
    base_url = "https://pinterest-pro.ru"
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as csvfile:
        writer = csv.writer(csvfile, delimiter=',', quotechar='"', quoting=csv.QUOTE_ALL)
        writer.writerow(['Title', 'Media URL', 'Pinterest board', 'Description', 'Thumbnail', 'Link', 'Publish date', 'Keywords'])
        for post in posts:
            title = clean_text(post.get('title', ''))
            description = clean_text(post.get('text', ''))
            hashtags = clean_text(post.get('hashtags', ''))
            media_url = post.get('media_url', '')
            if media_url and media_url.startswith('/'):
                media_url = base_url + media_url
            thumbnail = post.get('thumbnail_url', '')
            if thumbnail and thumbnail.startswith('/'):
                thumbnail = base_url + thumbnail
            created_at = post.get('created_at', '')
            if created_at and hasattr(created_at, 'strftime'):
                created_at = created_at.strftime('%Y-%m-%d %H:%M:%S')
            writer.writerow([
                title,
                media_url,
                board_name,
                description,
                thumbnail,
                post.get('post_link', ''),
                created_at,
                hashtags
            ])
    return filepath
