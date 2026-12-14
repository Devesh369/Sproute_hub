from datetime import date
from django.core.management.base import BaseCommand
from apps.accounts.models import StaffProfile, User
from apps.content.models import GalleryItem, StorySection, TeamMember
from apps.core.models import Holiday, SiteSettings
from apps.menu.models import Addon, ItemVariant, Menu, MenuCategory, MenuItem


class Command(BaseCommand):
    help = "Seed demo data for Sproute Hub"

    def handle(self, *args, **options):
        SiteSettings.get_solo()
        Holiday.objects.get_or_create(date=date(2026, 1, 26), defaults={"reason": "Republic Day"})
        Holiday.objects.get_or_create(date=date(2026, 8, 15), defaults={"reason": "Independence Day"})

        staff_specs = [
            ("9000000001", "Aarav Patel", "owner@sproutecafe.com", User.ROLE_OWNER),
            ("9000000002", "Meera Shah", "manager@sproutecafe.com", User.ROLE_MANAGER),
            ("9000000003", "Rohan Desai", "staff@sproutecafe.com", User.ROLE_STAFF),
            ("9000000004", "Kavya Mehta", "editor@sproutecafe.com", User.ROLE_EDITOR),
            ("9000000005", "Dev Joshi", "appadmin@sproutecafe.com", User.ROLE_APP_ADMIN),
        ]
        for phone, name, email, role in staff_specs:
            user, created = User.objects.get_or_create(
                phone=phone,
                defaults={"name": name, "email": email, "role": role, "is_staff": True},
            )
            if created:
                user.set_password("Sproute@123")
                user.save()
            StaffProfile.objects.get_or_create(
                user=user,
                defaults={"totp_enabled": user.requires_2fa},
            )

        User.objects.get_or_create(
            phone="9876543210",
            defaults={"name": "Priya Guest", "email": "priya@example.com", "role": User.ROLE_GUEST},
        )

        food_menu, _ = Menu.objects.get_or_create(name="Food", defaults={"sort_order": 1})
        bev_menu, _ = Menu.objects.get_or_create(name="Beverages", defaults={"sort_order": 2})

        bowls, _ = MenuCategory.objects.get_or_create(
            menu=food_menu,
            name="Nourish Bowls",
            defaults={"sort_order": 1, "available_for_pickup": True},
        )
        toast, _ = MenuCategory.objects.get_or_create(
            menu=food_menu,
            name="Artisan Toasts",
            defaults={"sort_order": 2, "available_for_pickup": True},
        )
        coffee, _ = MenuCategory.objects.get_or_create(
            menu=bev_menu,
            name="Specialty Coffee",
            defaults={"sort_order": 1, "available_for_pickup": True},
        )

        item1, _ = MenuItem.objects.get_or_create(
            slug="avocado-sprout-bowl",
            defaults={
                "category": bowls,
                "name": "Avocado & Sprout Nourish Bowl",
                "name_gu": "એવોકાડો અને ફણગાવેલા કઠોળ બાઉલ",
                "name_hi": "एवोकाडो और स्प्राउट बाउल",
                "description": "Quinoa, sprouted moong, charred corn, avocado, and herb tahini dressing.",
                "price_paise": 34000,
                "tags": ["vegan", "gf", "high-protein"],
                "prep_minutes": 15,
                "in_stock": True,
                "sort_order": 1,
            },
        )
        ItemVariant.objects.get_or_create(item=item1, name="Regular", defaults={"price_delta_paise": 0, "is_default": True})
        ItemVariant.objects.get_or_create(item=item1, name="Large", defaults={"price_delta_paise": 9000, "is_default": False})
        Addon.objects.get_or_create(item=item1, name="Extra Avocado", defaults={"price_paise": 8000})

        MenuItem.objects.get_or_create(
            slug="truffle-mushroom-sourdough",
            defaults={
                "category": toast,
                "name": "Truffle Mushroom Sourdough",
                "name_gu": "ટ્રફલ મશરૂમ સારડો ટોસ્ટ",
                "name_hi": "ट्रफल मशरूम सोरडॉ टोस्ट",
                "description": "Wild mushrooms, thyme butter, and house-baked sourdough.",
                "price_paise": 29000,
                "tags": ["veg", "chef-special"],
                "prep_minutes": 12,
                "in_stock": True,
                "sort_order": 1,
            },
        )

        MenuItem.objects.get_or_create(
            slug="iced-jaggery-oat-latte",
            defaults={
                "category": coffee,
                "name": "Iced Jaggery Oat Latte",
                "name_gu": "આઈસ્ડ ગોળ ઓટ લાટે",
                "name_hi": "आइस्ड गुड़ ओट लाटे",
                "description": "Single-origin Chikmagalur espresso, organic jaggery syrup, oat milk.",
                "price_paise": 22000,
                "tags": ["vegan", "iced"],
                "prep_minutes": 5,
                "in_stock": True,
                "sort_order": 1,
            },
        )

        StorySection.objects.get_or_create(
            title="The 1954 Row House",
            defaults={
                "subtitle": "Restored heritage brick, sunlit courtyard, and slow mornings.",
                "body": "Sproute Hub began in a lovingly restored 1954 Navrangpura row house. We kept the lime-plaster walls, Athangudi tiles, and neem shade while building a contemporary plant-forward kitchen.",
                "image_url": "https://images.unsplash.com/photo-1554118811-1e0d58224f24?auto=format&fit=crop&w=900&q=80",
                "sort_order": 1,
            },
        )
        TeamMember.objects.get_or_create(
            name="Aarav Patel",
            defaults={
                "role": "Founder & Roaster",
                "bio": "Passionate about Indian single-origin coffee and community spaces.",
                "photo_url": "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=400&q=80",
                "sort_order": 1,
            },
        )
        TeamMember.objects.get_or_create(
            name="Kavya Mehta",
            defaults={
                "role": "Head Chef",
                "bio": "Crafts seasonal Gujarati-inspired bowls and sourdough plates.",
                "photo_url": "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=400&q=80",
                "sort_order": 2,
            },
        )
        GalleryItem.objects.get_or_create(
            title="Courtyard Morning Light",
            defaults={
                "media_type": GalleryItem.TYPE_PHOTO,
                "image_url": "https://images.unsplash.com/photo-1501339847302-ac426a4a7cbb?auto=format&fit=crop&w=800&q=80",
                "caption": "Morning sun through the neem courtyard",
                "sort_order": 1,
            },
        )
        GalleryItem.objects.get_or_create(
            title="Pour-Over Bar",
            defaults={
                "media_type": GalleryItem.TYPE_REEL,
                "image_url": "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?auto=format&fit=crop&w=800&q=80",
                "caption": "Slow pour-over ritual at the coffee bar",
                "sort_order": 2,
            },
        )

        self.stdout.write(self.style.SUCCESS("Seeded Sproute Hub demo data."))
