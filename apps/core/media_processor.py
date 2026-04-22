import os
import re
import httpx
from pathlib import Path
from django.conf import settings
from transliterate import translit

def slugify_title(title: str, max_len: int = 60) -> str:
    """Транслитерация и очистка заголовка для имени файла."""
    # Транслитерация кириллицы в латиницу
    slug = translit(title, 'ru', reversed=True)
    # Замена всех небуквенно-цифровых символов на подчёркивания
    slug = re.sub(r'[^\w\-_.]', '_', slug)
    # Удаление множественных подчёркиваний
    slug = re.sub(r'_+', '_', slug)
    # Удаление подчёркиваний в начале и конце
    slug = slug.strip('_')
    # Обрезаем до max_len
    if len(slug) > max_len:
        slug = slug[:max_len].rstrip('_')
    return slug

def get_file_extension(url: str, content_type: str = None) -> str:
    """Определяет расширение файла по URL или Content-Type."""
    parsed = Path(url)
    ext = parsed.suffix.lower()
    if ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.mp4', '.mov']:
        return ext[1:]
    if content_type:
        if 'image/jpeg' in content_type:
            return 'jpg'
        elif 'image/png' in content_type:
            return 'png'
        elif 'video/mp4' in content_type:
            return 'mp4'
    return 'jpg'

async def download_media(url: str, proxy: str = None, post_title: str = '', post_id: str = '') -> str:
    """
    Скачивает файл по URL, сохраняет в media/tgpe-images/.
    Имя файла формируется из транслитерированного заголовка (или post_id, если заголовок пуст).
    Возвращает локальный URL для доступа через веб.
    """
    if not url:
        return ''
    # Определяем расширение
    ext = get_file_extension(url)
    # Формируем имя файла
    if post_title:
        base_name = slugify_title(post_title, max_len=80)
    else:
        base_name = post_id or 'unknown'
    filename = f"{base_name}.{ext}"
    # Обеспечиваем уникальность (если файл существует, добавляем суффикс)
    local_path = Path(settings.MEDIA_ROOT) / 'tgpe-images' / filename
    counter = 1
    while local_path.exists():
        name_part = f"{base_name}_{counter}"
        filename = f"{name_part}.{ext}"
        local_path = Path(settings.MEDIA_ROOT) / 'tgpe-images' / filename
        counter += 1
    local_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Скачиваем
    async with httpx.AsyncClient(proxy=proxy, timeout=60) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        content = resp.content
        # Если расширение не удалось определить из URL, пробуем из Content-Type
        if ext == 'jpg' and 'content-type' in resp.headers:
            new_ext = get_file_extension(url, resp.headers['content-type'])
            if new_ext != 'jpg':
                ext = new_ext
                filename = f"{base_name}.{ext}"
                local_path = Path(settings.MEDIA_ROOT) / 'tgpe-images' / filename
        with open(local_path, 'wb') as f:
            f.write(content)
    
    # Формируем URL для доступа (через MEDIA_URL)
    relative_path = f"tgpe-images/{filename}"
    local_url = f"{settings.MEDIA_URL}{relative_path}"
    return local_url
