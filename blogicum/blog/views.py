
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()

POSTS_PER_PAGE = 10


def get_published_posts(posts):
    """Получить доступные посетителям публикации."""
    return posts.filter(
        is_published=True,
        pub_date__lte=timezone.now(),
        category__is_published=True,
    )


def prepare_posts(posts):
    """Оптимизировать запросы и добавить количество комментариев."""
    return (
        posts.select_related(
            'author',
            'category',
            'location',
        )
        .annotate(comment_count=Count('comments'))
        .order_by('-pub_date')
    )


def get_page(request, posts):
    """Разбить список публикаций на страницы."""
    paginator = Paginator(posts, POSTS_PER_PAGE)
    return paginator.get_page(request.GET.get('page'))


def index(request):
    """Главная страница со списком публикаций."""
    posts = get_published_posts(Post.objects.all())
    posts = prepare_posts(posts)

    return render(
        request,
        'blog/index.html',
        {'page_obj': get_page(request, posts)},
    )


def post_detail(request, post_id):
    """Просмотр отдельной публикации."""
    post = get_object_or_404(
        Post.objects.select_related(
            'author',
            'category',
            'location',
        ),
        pk=post_id,
    )

    if post.author != request.user:
        post = get_object_or_404(
            get_published_posts(Post.objects),
            pk=post_id,
        )

    context = {
        'post': post,
        'form': CommentForm(),
        'comments': post.comments.select_related('author'),
    }

    return render(request, 'blog/detail.html', context)


def category_posts(request, category_slug):
    """Показать публикации выбранной категории."""
    category = get_object_or_404(
        Category,
        slug=category_slug,
        is_published=True,
    )

    posts = get_published_posts(category.posts.all())
    posts = prepare_posts(posts)

    context = {
        'category': category,
        'page_obj': get_page(request, posts),
    }

    return render(request, 'blog/category.html', context)


def profile(request, username):
    """Страница профиля пользователя."""
    profile_user = get_object_or_404(
        User,
        username=username,
    )

    posts = profile_user.posts.all()

    if request.user != profile_user:
        posts = get_published_posts(posts)

    posts = prepare_posts(posts)

    context = {
        'profile': profile_user,
        'page_obj': get_page(request, posts),
    }

    return render(request, 'blog/profile.html', context)


@login_required
def edit_profile(request):
    """Изменение личных данных пользователя."""
    form = ProfileForm(
        request.POST or None,
        instance=request.user,
    )

    if form.is_valid():
        form.save()
        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    return render(
        request,
        'blog/user.html',
        {'form': form},
    )


@login_required
def create_post(request):
    """Создание новой публикации."""
    form = PostForm(
        request.POST or None,
        files=request.FILES or None,
    )

    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()

        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    return render(
        request,
        'blog/create.html',
        {'form': form},
    )


@login_required
def edit_post(request, post_id):
    """Редактирование публикации её автором."""
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)

    form = PostForm(
        request.POST or None,
        files=request.FILES or None,
        instance=post,
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(
        request,
        'blog/create.html',
        {'form': form},
    )


@login_required
def delete_post(request, post_id):
    """Удаление собственной публикации."""
    post = get_object_or_404(Post, pk=post_id)

    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        post.delete()
        return redirect(
            'blog:profile',
            username=request.user.username,
        )

    form = PostForm(instance=post)

    return render(
        request,
        'blog/create.html',
        {'form': form},
    )


@login_required
def add_comment(request, post_id):
    """Добавление комментария к публикации."""
    post = get_object_or_404(
        get_published_posts(Post.objects),
        pk=post_id,
    )

    form = CommentForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()

    return redirect('blog:post_detail', post_id=post_id)


@login_required
def edit_comment(request, post_id, comment_id):
    """Редактирование собственного комментария."""
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)

    form = CommentForm(
        request.POST or None,
        instance=comment,
    )

    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post_id)

    return render(
        request,
        'blog/comment.html',
        {
            'form': form,
            'comment': comment,
        },
    )


@login_required
def delete_comment(request, post_id, comment_id):
    """Удаление собственного комментария."""
    comment = get_object_or_404(
        Comment,
        pk=comment_id,
        post_id=post_id,
    )

    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)

    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post_id)

    return render(
        request,
        'blog/comment.html',
        {'comment': comment},
    )
