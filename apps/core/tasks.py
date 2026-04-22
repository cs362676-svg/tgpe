from celery import shared_task
from django.utils import timezone
from tgpe_channels.models import Channel, Post
from tgpe_logs.models import LogEntry
from .parser import TelegramParser
from .csv_generator import generate_csv
from .media_processor import download_media
from django.conf import settings
from tgpe_core.models import StopWordsConfig
import os
import asyncio
from dotenv import load_dotenv

load_dotenv()

@shared_task
def parse_channel_task(channel_id):
    channel = Channel.objects.get(id=channel_id)
    
    remove_emoji = getattr(channel, 'remove_emoji', True)
    call_to_action = getattr(channel, 'call_to_action', '')
    stop_words_config = StopWordsConfig.get_config()
    stop_words = stop_words_config.get_words_list()
    
    proxy_host = os.getenv('PROXY_HOST')
    proxy_port = os.getenv('PROXY_PORT')
    proxy_user = os.getenv('PROXY_USER')
    proxy_pass = os.getenv('PROXY_PASS')
    proxy_type = os.getenv('PROXY_TYPE', 'socks5')
    proxy_url = None
    if proxy_host and proxy_port:
        if proxy_user and proxy_pass:
            proxy_url = f"{proxy_type}://{proxy_user}:{proxy_pass}@{proxy_host}:{proxy_port}"
        else:
            proxy_url = f"{proxy_type}://{proxy_host}:{proxy_port}"
    
    parser = TelegramParser(proxy=proxy_url)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    target = getattr(channel, 'parse_limit', 50)
    new_posts_count = 0
    before = None
    
    while new_posts_count < target:
        page_posts = loop.run_until_complete(
            parser.parse_channel_page(channel.username, before=before,
                                      remove_emoji=remove_emoji,
                                      call_to_action=call_to_action)
        )
        if not page_posts:
            break
        
        for post_data in page_posts:
            if new_posts_count >= target:
                break
            if any(word in post_data['text'].lower() for word in stop_words):
                continue
            
            media_url_local = ''
            if post_data.get('media_url'):
                media_url_local = loop.run_until_complete(
                    download_media(post_data['media_url'],
                                   proxy=proxy_url,
                                   post_title=post_data['title'],
                                   post_id=post_data['telegram_post_id'])
                )
            thumbnail_local = ''
            if post_data.get('thumbnail_url'):
                thumbnail_local = loop.run_until_complete(
                    download_media(post_data['thumbnail_url'],
                                   proxy=proxy_url,
                                   post_title=post_data['title'] + '_thumb',
                                   post_id=post_data['telegram_post_id'] + '_thumb')
                )
            
            post, created = Post.objects.get_or_create(
                telegram_post_id=post_data['telegram_post_id'],
                defaults={
                    'channel': channel,
                    'title': post_data['title'],
                    'text': post_data['text'],
                    'post_link': post_data['post_link'],
                    'hashtags': post_data['hashtags'],
                    'created_at': post_data['created_at'],
                    'media_url': media_url_local,
                    'media_type': post_data.get('media_type', 'none'),
                    'thumbnail_url': thumbnail_local,
                }
            )
            if created:
                new_posts_count += 1
            before = post_data['telegram_post_id'].split('_')[-1]
        
        loop.run_until_complete(asyncio.sleep(0.5))
    
    channel.last_parsed_at = timezone.now()
    channel.save()
    LogEntry.objects.create(
        channel=channel,
        level='INFO',
        message=f'Собрано новых постов с медиа: {new_posts_count} (требовалось {target})'
    )
    return new_posts_count

@shared_task
def generate_csv_task(channel_id, board, limit):
    channel = Channel.objects.get(id=channel_id)
    posts = Post.objects.filter(channel=channel).order_by('-created_at')[:limit]
    data = []
    for p in posts:
        data.append({
            'title': p.title,
            'media_url': p.media_url,
            'text': p.text,
            'thumbnail_url': p.thumbnail_url,
            'post_link': p.post_link,
            'created_at': p.created_at,
            'hashtags': p.hashtags,
        })
    filepath = generate_csv(data, board, settings.CSV_DIR)
    return filepath
