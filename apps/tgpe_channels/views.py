from rest_framework import generics
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import reverse
from .models import Channel, Post
from .serializers import ChannelSerializer, PostSerializer
from apps.core.tasks import parse_channel_task, generate_csv_task
import csv
import io
import re

def clean_text(text):
    if not text:
        return ''
    text = text.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

class ChannelListCreateView(generics.ListCreateAPIView):
    queryset = Channel.objects.all()
    serializer_class = ChannelSerializer

class ChannelDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Channel.objects.all()
    serializer_class = ChannelSerializer

class PostListCreateView(generics.ListCreateAPIView):
    queryset = Post.objects.all()
    serializer_class = PostSerializer

class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Post.objects.all()
    serializer_class = PostSerializer

@api_view(['POST'])
def parse_channel(request, pk):
    channel = get_object_or_404(Channel, pk=pk)
    parse_channel_task.delay(channel.id)
    return Response({'status': 'parsing started'})

@api_view(['POST'])
def generate_csv(request, pk):
    channel = get_object_or_404(Channel, pk=pk)
    board = request.data.get('board', '')
    limit = int(request.data.get('limit', 100))
    task = generate_csv_task.delay(channel.id, board, limit)
    return Response({'task_id': task.id})

@staff_member_required
def export_selected_posts(request):
    if request.method == 'POST':
        post_ids_str = request.POST.get('post_ids', '')
        if post_ids_str:
            post_ids = [int(x) for x in post_ids_str.split(',') if x]
        else:
            post_ids = []
        board_name = request.POST.get('board_name', '').strip()
        if not board_name:
            board_name = "Pinterest Board"
        posts = Post.objects.filter(id__in=post_ids).order_by('-created_at')
        output = io.StringIO()
        writer = csv.writer(output, delimiter=',', quotechar='"', quoting=csv.QUOTE_ALL)
        writer.writerow(['Title', 'Media URL', 'Pinterest board', 'Description', 'Thumbnail', 'Link', 'Publish date', 'Keywords'])
        base_url = "https://pinterest-pro.ru"
        for p in posts:
            title = clean_text(p.title)
            description = clean_text(p.text)
            hashtags = clean_text(p.hashtags)
            media_url = p.media_url
            if media_url and media_url.startswith('/'):
                media_url = base_url + media_url
            thumbnail = p.thumbnail_url
            if thumbnail and thumbnail.startswith('/'):
                thumbnail = base_url + thumbnail
            created_at = p.created_at.strftime('%Y-%m-%d %H:%M:%S') if p.created_at else ''
            writer.writerow([
                title,
                media_url,
                board_name,
                description,
                thumbnail,
                p.post_link,
                created_at,
                hashtags
            ])
        response = HttpResponse(output.getvalue(), content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = f'attachment; filename="pinterest_{board_name}_{len(posts)}.csv"'
        return response

    post_ids = request.GET.getlist('ids[]')
    if not post_ids:
        return HttpResponseRedirect(reverse('admin:tgpe_channels_post_changelist'))
    post_ids_str = ','.join(post_ids)
    posts = Post.objects.filter(id__in=post_ids)
    return render(request, 'admin/tgpe_channels/export_csv.html', {'posts': posts, 'post_ids': post_ids_str})
