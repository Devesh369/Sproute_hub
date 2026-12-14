from django.db import models


class StorySection(models.Model):
    title = models.CharField(max_length=160)
    subtitle = models.CharField(max_length=240, blank=True, default="")
    body = models.TextField()
    image_url = models.URLField(blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "story_sections"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.title


class TeamMember(models.Model):
    name = models.CharField(max_length=120)
    role = models.CharField(max_length=120)
    bio = models.TextField()
    photo_url = models.URLField(blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "team_members"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.name} ({self.role})"


class GalleryItem(models.Model):
    TYPE_PHOTO = "photo"
    TYPE_REEL = "reel"
    TYPE_CHOICES = [
        (TYPE_PHOTO, "Photo"),
        (TYPE_REEL, "Reel"),
    ]

    title = models.CharField(max_length=140)
    media_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_PHOTO)
    image_url = models.URLField()
    video_url = models.URLField(blank=True, default="")
    caption = models.CharField(max_length=240, blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "gallery_items"
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.title
