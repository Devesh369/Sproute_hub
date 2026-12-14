from django.core.cache import cache
from django.db import models
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils.text import slugify

MENU_CACHE_KEY = "sproute:public_menu_v1"
MENU_ITEM_CACHE_PREFIX = "sproute:menu_item_v1:"


def invalidate_menu_cache(slug: str | None = None):
    cache.delete(MENU_CACHE_KEY)
    if slug:
        cache.delete(f"{MENU_ITEM_CACHE_PREFIX}{slug}")


class Menu(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "menus"
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class MenuCategory(models.Model):
    menu = models.ForeignKey(Menu, on_delete=models.CASCADE, related_name="categories")
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    image = models.ImageField(upload_to="menu/categories/", blank=True, null=True)
    image_url = models.URLField(blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)
    available_for_pickup = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "menu_categories"
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.menu.name}-{self.name}")
            slug = base
            idx = 1
            while MenuCategory.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def display_image(self):
        if self.image:
            return self.image.url
        return self.image_url

    def __str__(self):
        return f"{self.menu.name} - {self.name}"


class MenuItem(models.Model):
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=160)
    name_gu = models.CharField(max_length=160, blank=True, default="")
    name_hi = models.CharField(max_length=160, blank=True, default="")
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.TextField(blank=True, default="")
    price_paise = models.PositiveIntegerField()
    tags = models.JSONField(default=list, blank=True)
    prep_minutes = models.PositiveIntegerField(default=15)
    in_stock = models.BooleanField(default=True)
    image_url = models.URLField(blank=True, default="")
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "menu_items"
        ordering = ["sort_order", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            idx = 1
            while MenuItem.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{idx}"
                idx += 1
            self.slug = slug
        super().save(*args, **kwargs)

    @property
    def price_rupees(self) -> int:
        return self.price_paise // 100

    def __str__(self):
        return self.name


class ItemVariant(models.Model):
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="variants")
    name = models.CharField(max_length=80)
    price_delta_paise = models.IntegerField(default=0)
    is_default = models.BooleanField(default=False)

    class Meta:
        db_table = "item_variants"
        ordering = ["id"]

    def __str__(self):
        return f"{self.item.name} ({self.name})"


class Addon(models.Model):
    item = models.ForeignKey(MenuItem, on_delete=models.CASCADE, related_name="addons")
    name = models.CharField(max_length=80)
    price_paise = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)

    class Meta:
        db_table = "addons"
        ordering = ["id"]

    def __str__(self):
        return f"{self.item.name} + {self.name}"


@receiver([post_save, post_delete], sender=Menu)
@receiver([post_save, post_delete], sender=MenuCategory)
@receiver([post_save, post_delete], sender=ItemVariant)
@receiver([post_save, post_delete], sender=Addon)
def _clear_menu_cache(sender, instance, **kwargs):
    slug = None
    if hasattr(instance, "item") and instance.item_id:
        slug = instance.item.slug
    invalidate_menu_cache(slug=slug)


@receiver([post_save, post_delete], sender=MenuItem)
def _clear_item_cache(sender, instance, **kwargs):
    invalidate_menu_cache(slug=instance.slug)
