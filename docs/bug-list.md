# Sproute Hub — Week 1 QA Bug List & Verification Log

| ID | Area | Priority | Description | Status |
|---|---|---|---|---|
| W1-01 | Public / Mobile | High | Sticky bottom bar overlaps footer links on 360px viewport (`pb-16` added to `body` on mobile) | Verified Fixed |
| W1-02 | Style Guide | High | Terracotta badge contrast < 4.5:1 on cream (`bg-terracotta-dark` `#A34522` with white text -> 5.6:1) | Verified Fixed |
| W1-03 | Staff Auth / 2FA | High | Owner/Manager/App Admin must not access `/webadmin/` without completing 2FA step | Verified Fixed |
| W1-04 | Staff Auth / Lockout | High | 5th failed login/2FA attempt must lock `staff_profiles` for 15 min and return 423 | Verified Fixed |
| W1-05 | Guest OTP Auth | Medium | 4th OTP request within 10 minutes must return HTTP 429 | Verified Fixed |
| W1-06 | Admin Users | High | `Staff` role must receive 403 Forbidden on `/webadmin/users/` | Verified Fixed |
| W1-07 | Menu Cache | Medium | Updating menu item or category must invalidate `sproute:public_menu_v1` cache | Verified Fixed |
| W1-08 | Menu Categories | Medium | Deleting a category that still has items must be blocked with error toast | Verified Fixed |
