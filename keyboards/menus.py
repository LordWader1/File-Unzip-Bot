from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import config


def main_menu() -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton("👤 My Profile", callback_data="my_profile"),
            InlineKeyboardButton("💎 Premium Info", callback_data="premium_info"),
        ],
    ]
    social_row = []
    if config.CHANNEL_USERNAME:
        social_row.append(InlineKeyboardButton("📢 Updates Channel", url=config.CHANNEL_URL))
    if config.OWNER_USERNAME:
        social_row.append(InlineKeyboardButton("👨‍💻 Owner", url=config.OWNER_URL))
    if social_row:
        rows.append(social_row)
    rows.append([
        InlineKeyboardButton("❓ Help", callback_data="help_menu"),
        InlineKeyboardButton("📜 Terms of Use", callback_data="terms_info"),
    ])
    return InlineKeyboardMarkup(rows)


def premium_contact_keyboard() -> InlineKeyboardMarkup:
    rows = []
    if config.OWNER_USERNAME:
        rows.append([InlineKeyboardButton(f"👨‍💻 Contact Owner ({config.OWNER_USERNAME})", url=config.OWNER_URL)])
    if config.CHANNEL_USERNAME:
        rows.append([InlineKeyboardButton(f"📢 Join {config.CHANNEL_USERNAME}", url=config.CHANNEL_URL)])
    return InlineKeyboardMarkup(rows)


def force_sub_keyboard(invite_link: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=invite_link)],
        [InlineKeyboardButton("✅ I Joined / Try Again", callback_data="check_fsub")],
    ])


def verify_keyboard(short_url: str, tutorial_url: str | None = None) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton("🔗 Verify Now (Unlock Access)", url=short_url)]]
    if tutorial_url:
        rows.append([InlineKeyboardButton("📺 How to Verify?", url=tutorial_url)])
    if config.OWNER_USERNAME:
        rows.append([InlineKeyboardButton("💎 Skip Ads - Buy Premium", url=config.OWNER_URL)])
    return InlineKeyboardMarkup(rows)


def admin_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📊 Bot Stats", callback_data="admin_stats"),
            InlineKeyboardButton("💎 Premium Users", callback_data="admin_premium"),
        ],
        [
            InlineKeyboardButton("🆓 Free User Limits", callback_data="admin_free_limit"),
            InlineKeyboardButton("📢 Force Subscribe", callback_data="admin_fsub"),
        ],
        [
            InlineKeyboardButton("🗑 Auto-Delete Files", callback_data="admin_autodelete"),
            InlineKeyboardButton("⏱ Time Limits", callback_data="admin_time_limits"),
        ],
        [
            InlineKeyboardButton("🔗 Shortener / Verify", callback_data="admin_shortener"),
            InlineKeyboardButton("🛡 Anti-Bypass & Bans", callback_data="admin_antibypass"),
        ],
        [
            InlineKeyboardButton("📦 Split & Auto-Split", callback_data="admin_split"),
            InlineKeyboardButton("📣 Broadcast", callback_data="admin_broadcast"),
        ],
    ])


def admin_free_limit_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("free_daily_limit", -1)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(1, "1/day"), callback_data="admin_set_free_limit:1"),
            InlineKeyboardButton(_lbl(2, "2/day"), callback_data="admin_set_free_limit:2"),
            InlineKeyboardButton(_lbl(3, "3/day"), callback_data="admin_set_free_limit:3"),
        ],
        [
            InlineKeyboardButton(_lbl(5, "5/day"), callback_data="admin_set_free_limit:5"),
            InlineKeyboardButton(_lbl(10, "10/day"), callback_data="admin_set_free_limit:10"),
            InlineKeyboardButton(_lbl(20, "20/day"), callback_data="admin_set_free_limit:20"),
        ],
        [
            InlineKeyboardButton(_lbl(0, "🚫 Disable (0)"), callback_data="admin_set_free_limit:0"),
            InlineKeyboardButton(_lbl(-1, "♾ Unlimited"), callback_data="admin_set_free_limit:-1"),
        ],
        [InlineKeyboardButton("✏️ Custom Daily Limit", callback_data="admin_free_limit_custom")],
        [
            InlineKeyboardButton("📦 Max File Size", callback_data="admin_free_maxsize"),
            InlineKeyboardButton("🔄 Reset Free Quotas", callback_data="admin_reset_quotas"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_free_maxsize_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("free_max_file_size_mb", 2000)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(50, "50 MB"), callback_data="admin_set_maxsize:50"),
            InlineKeyboardButton(_lbl(100, "100 MB"), callback_data="admin_set_maxsize:100"),
            InlineKeyboardButton(_lbl(250, "250 MB"), callback_data="admin_set_maxsize:250"),
        ],
        [
            InlineKeyboardButton(_lbl(500, "500 MB"), callback_data="admin_set_maxsize:500"),
            InlineKeyboardButton(_lbl(1000, "1000 MB"), callback_data="admin_set_maxsize:1000"),
            InlineKeyboardButton(_lbl(2000, "2000 MB"), callback_data="admin_set_maxsize:2000"),
        ],
        [InlineKeyboardButton("✏️ Custom Size (MB)", callback_data="admin_free_maxsize_custom")],
        [InlineKeyboardButton("🔙 Back to Free Limits", callback_data="admin_free_limit")],
    ])


def admin_fsub_menu(settings: dict) -> InlineKeyboardMarkup:
    enabled = settings.get("force_sub_enabled", False)
    toggle_text = "🔴 Disable Force Sub" if enabled else "🟢 Enable Force Sub"

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_text, callback_data="admin_fsub_toggle")],
        [
            InlineKeyboardButton("📢 Set Channel / ID", callback_data="admin_fsub_set_channel"),
            InlineKeyboardButton("🔗 Custom Invite Link", callback_data="admin_fsub_set_link"),
        ],
        [InlineKeyboardButton("🗑 Clear Channel", callback_data="admin_fsub_clear")],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_autodelete_menu(settings: dict) -> InlineKeyboardMarkup:
    user_en = settings.get("user_auto_delete_enabled", True)
    result_en = settings.get("auto_delete_enabled", True)
    user_toggle = "🟢 User ZIP Delete: ON" if user_en else "🔴 User ZIP Delete: OFF"
    result_toggle = "🟢 Result Files Delete: ON" if result_en else "🔴 Result Files Delete: OFF"

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(user_toggle, callback_data="admin_user_ad_toggle")],
        [InlineKeyboardButton("⏱ Set User ZIP Delete Time", callback_data="admin_user_ad_menu")],
        [InlineKeyboardButton(result_toggle, callback_data="admin_autodelete_toggle")],
        [InlineKeyboardButton("⏱ Set Result Files Delete Time", callback_data="admin_result_ad_menu")],
        [
            InlineKeyboardButton("🔴 Turn Off All", callback_data="admin_ad_disable_all"),
            InlineKeyboardButton("🟢 Turn On All", callback_data="admin_ad_enable_all"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_user_ad_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("user_auto_delete_time", 300)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(60, "1m"), callback_data="admin_user_ad_time:60"),
            InlineKeyboardButton(_lbl(300, "5m"), callback_data="admin_user_ad_time:300"),
            InlineKeyboardButton(_lbl(600, "10m"), callback_data="admin_user_ad_time:600"),
        ],
        [
            InlineKeyboardButton(_lbl(1800, "30m"), callback_data="admin_user_ad_time:1800"),
            InlineKeyboardButton(_lbl(3600, "1h"), callback_data="admin_user_ad_time:3600"),
        ],
        [InlineKeyboardButton("✏️ Custom User ZIP Time", callback_data="admin_user_ad_time_custom")],
        [InlineKeyboardButton("🔙 Back to Auto-Delete", callback_data="admin_autodelete")],
    ])


def admin_result_ad_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("auto_delete_time", 43200)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(300, "5m"), callback_data="admin_ad_time:300"),
            InlineKeyboardButton(_lbl(1800, "30m"), callback_data="admin_ad_time:1800"),
            InlineKeyboardButton(_lbl(3600, "1h"), callback_data="admin_ad_time:3600"),
        ],
        [
            InlineKeyboardButton(_lbl(21600, "6h"), callback_data="admin_ad_time:21600"),
            InlineKeyboardButton(_lbl(43200, "12h"), callback_data="admin_ad_time:43200"),
            InlineKeyboardButton(_lbl(86400, "24h"), callback_data="admin_ad_time:86400"),
        ],
        [InlineKeyboardButton("✏️ Custom Result Files Time", callback_data="admin_ad_time_custom")],
        [InlineKeyboardButton("🔙 Back to Auto-Delete", callback_data="admin_autodelete")],
    ])


def admin_time_limits_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🗑 Auto-Delete Time", callback_data="admin_autodelete"),
            InlineKeyboardButton("⏳ Free Cooldown Time", callback_data="admin_cooldown_menu"),
        ],
        [
            InlineKeyboardButton("🔗 Token Access Time", callback_data="admin_short_duration"),
            InlineKeyboardButton("💎 Default Premium Days", callback_data="admin_prem_days_custom"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_cooldown_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("free_cooldown_seconds", 0)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(0, "Off (0s)"), callback_data="admin_cd_time:0"),
            InlineKeyboardButton(_lbl(30, "30s"), callback_data="admin_cd_time:30"),
            InlineKeyboardButton(_lbl(60, "1m"), callback_data="admin_cd_time:60"),
        ],
        [
            InlineKeyboardButton(_lbl(120, "2m"), callback_data="admin_cd_time:120"),
            InlineKeyboardButton(_lbl(300, "5m"), callback_data="admin_cd_time:300"),
            InlineKeyboardButton(_lbl(600, "10m"), callback_data="admin_cd_time:600"),
        ],
        [InlineKeyboardButton("✏️ Custom Cooldown Time", callback_data="admin_cd_time_custom")],
        [InlineKeyboardButton("🔙 Back to Time Limits", callback_data="admin_time_limits")],
    ])


def admin_premium_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("➕ Add Premium", callback_data="admin_prem_add"),
            InlineKeyboardButton("➖ Remove Premium", callback_data="admin_prem_remove"),
        ],
        [
            InlineKeyboardButton("📊 Prem Daily Limit", callback_data="admin_prem_limit_menu"),
            InlineKeyboardButton("📦 Prem Max Size", callback_data="admin_prem_maxsize_menu"),
        ],
        [
            InlineKeyboardButton("💎 Default Days", callback_data="admin_prem_days_custom"),
            InlineKeyboardButton("📦 Split Limits", callback_data="admin_split"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_prem_limit_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("prem_daily_limit", config.PREMIUM_DAILY_LIMIT)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(5, "5/day"), callback_data="admin_set_prem_limit:5"),
            InlineKeyboardButton(_lbl(10, "10/day"), callback_data="admin_set_prem_limit:10"),
            InlineKeyboardButton(_lbl(20, "20/day"), callback_data="admin_set_prem_limit:20"),
        ],
        [
            InlineKeyboardButton(_lbl(50, "50/day"), callback_data="admin_set_prem_limit:50"),
            InlineKeyboardButton(_lbl(100, "100/day"), callback_data="admin_set_prem_limit:100"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data="admin_set_prem_limit:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Daily Limit", callback_data="admin_prem_limit_custom")],
        [InlineKeyboardButton("🔙 Back to Premium Menu", callback_data="admin_premium")],
    ])


def admin_prem_maxsize_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("prem_max_file_size_mb", config.MAX_FILE_SIZE_MB)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(250, "250 MB"), callback_data="admin_set_prem_maxsize:250"),
            InlineKeyboardButton(_lbl(500, "500 MB"), callback_data="admin_set_prem_maxsize:500"),
            InlineKeyboardButton(_lbl(1000, "1000 MB"), callback_data="admin_set_prem_maxsize:1000"),
        ],
        [
            InlineKeyboardButton(_lbl(1500, "1500 MB"), callback_data="admin_set_prem_maxsize:1500"),
            InlineKeyboardButton(_lbl(2000, "2000 MB"), callback_data="admin_set_prem_maxsize:2000"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data="admin_set_prem_maxsize:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Size (MB)", callback_data="admin_prem_maxsize_custom")],
        [InlineKeyboardButton("🔙 Back to Premium Menu", callback_data="admin_premium")],
    ])


def admin_split_menu(settings: dict) -> InlineKeyboardMarkup:
    split_en = settings.get("split_enabled", True)
    auto_en = settings.get("auto_split_enabled", True)
    split_toggle = "🟢 Split Archives: ON" if split_en else "🔴 Split Archives: OFF"
    auto_label = "✂️ Auto-Split >2GB: ON" if auto_en else "✂️ Auto-Split >2GB: OFF"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(split_toggle, callback_data="admin_split_toggle")],
        [
            InlineKeyboardButton("📊 Split Daily Limits", callback_data="admin_split_daily_menu"),
            InlineKeyboardButton("📦 Split Total Size", callback_data="admin_split_size_menu"),
        ],
        [
            InlineKeyboardButton("🧩 Max Split Parts", callback_data="admin_split_parts_menu"),
            InlineKeyboardButton("⏳ Queue Timeout", callback_data="admin_split_timeout_menu"),
        ],
        [
            InlineKeyboardButton("⚙️ Concurrent Tasks", callback_data="admin_conc_menu"),
            InlineKeyboardButton(auto_label, callback_data="admin_autosplit_menu"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_split_daily_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🆓 Free Split/Day", callback_data="admin_split_free_daily_menu"),
            InlineKeyboardButton("💎 Prem Split/Day", callback_data="admin_split_prem_daily_menu"),
        ],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_split_free_daily_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("split_free_daily_limit", config.SPLIT_FREE_DAILY_LIMIT)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(1, "1/day"), callback_data="admin_set_sfree_daily:1"),
            InlineKeyboardButton(_lbl(2, "2/day"), callback_data="admin_set_sfree_daily:2"),
            InlineKeyboardButton(_lbl(5, "5/day"), callback_data="admin_set_sfree_daily:5"),
        ],
        [
            InlineKeyboardButton(_lbl(10, "10/day"), callback_data="admin_set_sfree_daily:10"),
            InlineKeyboardButton(_lbl(20, "20/day"), callback_data="admin_set_sfree_daily:20"),
            InlineKeyboardButton(_lbl(50, "50/day"), callback_data="admin_set_sfree_daily:50"),
        ],
        [
            InlineKeyboardButton(_lbl(0, "🚫 Disable (0)"), callback_data="admin_set_sfree_daily:0"),
            InlineKeyboardButton(_lbl(-1, "♾ Unlimited"), callback_data="admin_set_sfree_daily:-1"),
        ],
        [InlineKeyboardButton("✏️ Custom Free Split/Day", callback_data="admin_sfree_daily_custom")],
        [InlineKeyboardButton("🔙 Back to Split Daily Limits", callback_data="admin_split_daily_menu")],
    ])


def admin_split_prem_daily_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("split_prem_daily_limit", config.SPLIT_PREMIUM_DAILY_LIMIT)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(5, "5/day"), callback_data="admin_set_sprem_daily:5"),
            InlineKeyboardButton(_lbl(10, "10/day"), callback_data="admin_set_sprem_daily:10"),
            InlineKeyboardButton(_lbl(20, "20/day"), callback_data="admin_set_sprem_daily:20"),
        ],
        [
            InlineKeyboardButton(_lbl(50, "50/day"), callback_data="admin_set_sprem_daily:50"),
            InlineKeyboardButton(_lbl(100, "100/day"), callback_data="admin_set_sprem_daily:100"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data="admin_set_sprem_daily:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Prem Split/Day", callback_data="admin_sprem_daily_custom")],
        [InlineKeyboardButton("🔙 Back to Split Daily Limits", callback_data="admin_split_daily_menu")],
    ])


def admin_split_size_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🆓 Free Split Total Size", callback_data="admin_split_free_size_menu"),
            InlineKeyboardButton("💎 Prem Split Total Size", callback_data="admin_split_prem_size_menu"),
        ],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_split_total_size_menu(tier: str, current_mb: int) -> InlineKeyboardMarkup:
    prefix = "sfree" if tier == "free" else "sprem"

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current_mb == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(4096, "4 GB"), callback_data=f"admin_set_{prefix}_size:4096"),
            InlineKeyboardButton(_lbl(8192, "8 GB"), callback_data=f"admin_set_{prefix}_size:8192"),
            InlineKeyboardButton(_lbl(10240, "10 GB"), callback_data=f"admin_set_{prefix}_size:10240"),
        ],
        [
            InlineKeyboardButton(_lbl(20480, "20 GB"), callback_data=f"admin_set_{prefix}_size:20480"),
            InlineKeyboardButton(_lbl(51200, "50 GB"), callback_data=f"admin_set_{prefix}_size:51200"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data=f"admin_set_{prefix}_size:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Total Size (MB)", callback_data=f"admin_{prefix}_size_custom")],
        [InlineKeyboardButton("🔙 Back to Split Total Size", callback_data="admin_split_size_menu")],
    ])


def admin_split_parts_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("split_max_parts", config.SPLIT_MAX_PARTS)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(10, "10 parts"), callback_data="admin_set_split_parts:10"),
            InlineKeyboardButton(_lbl(25, "25 parts"), callback_data="admin_set_split_parts:25"),
            InlineKeyboardButton(_lbl(50, "50 parts"), callback_data="admin_set_split_parts:50"),
        ],
        [
            InlineKeyboardButton(_lbl(100, "100 parts"), callback_data="admin_set_split_parts:100"),
            InlineKeyboardButton(_lbl(200, "200 parts"), callback_data="admin_set_split_parts:200"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data="admin_set_split_parts:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Max Parts", callback_data="admin_split_parts_custom")],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_split_timeout_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("split_queue_timeout_seconds", config.SPLIT_QUEUE_TIMEOUT_SECONDS)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(900, "15m"), callback_data="admin_set_split_timeout:900"),
            InlineKeyboardButton(_lbl(1800, "30m"), callback_data="admin_set_split_timeout:1800"),
            InlineKeyboardButton(_lbl(3600, "1h"), callback_data="admin_set_split_timeout:3600"),
        ],
        [
            InlineKeyboardButton(_lbl(10800, "3h"), callback_data="admin_set_split_timeout:10800"),
            InlineKeyboardButton(_lbl(21600, "6h"), callback_data="admin_set_split_timeout:21600"),
            InlineKeyboardButton(_lbl(0, "Never (0)"), callback_data="admin_set_split_timeout:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Timeout", callback_data="admin_split_timeout_custom")],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_conc_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("max_concurrent_tasks", config.MAX_CONCURRENT_TASKS)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(1, "1 task"), callback_data="admin_set_conc:1"),
            InlineKeyboardButton(_lbl(2, "2 tasks"), callback_data="admin_set_conc:2"),
            InlineKeyboardButton(_lbl(3, "3 tasks"), callback_data="admin_set_conc:3"),
        ],
        [
            InlineKeyboardButton(_lbl(5, "5 tasks"), callback_data="admin_set_conc:5"),
            InlineKeyboardButton(_lbl(10, "10 tasks"), callback_data="admin_set_conc:10"),
            InlineKeyboardButton(_lbl(0, "♾ Unlimited"), callback_data="admin_set_conc:0"),
        ],
        [InlineKeyboardButton("✏️ Custom Concurrency", callback_data="admin_conc_custom")],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_autosplit_menu(settings: dict) -> InlineKeyboardMarkup:
    enabled = settings.get("auto_split_enabled", config.AUTO_SPLIT_ENABLED)
    current = settings.get("auto_split_chunk_mb", config.AUTO_SPLIT_CHUNK_MB)
    toggle_text = "🟢 Auto-Split: ON" if enabled else "🔴 Auto-Split: OFF"

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_text, callback_data="admin_autosplit_toggle")],
        [
            InlineKeyboardButton(_lbl(500, "500 MB"), callback_data="admin_set_as_chunk:500"),
            InlineKeyboardButton(_lbl(1000, "1000 MB"), callback_data="admin_set_as_chunk:1000"),
            InlineKeyboardButton(_lbl(1500, "1500 MB"), callback_data="admin_set_as_chunk:1500"),
        ],
        [
            InlineKeyboardButton(_lbl(1800, "1800 MB"), callback_data="admin_set_as_chunk:1800"),
            InlineKeyboardButton(_lbl(1900, "1900 MB"), callback_data="admin_set_as_chunk:1900"),
            InlineKeyboardButton(_lbl(1990, "1990 MB"), callback_data="admin_set_as_chunk:1990"),
        ],
        [InlineKeyboardButton("✏️ Custom Chunk Size (MB)", callback_data="admin_as_chunk_custom")],
        [InlineKeyboardButton("🔙 Back to Split Settings", callback_data="admin_split")],
    ])


def admin_cancel_menu(back_callback: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("❌ Cancel", callback_data=f"admin_cancel:{back_callback}")],
    ])


def admin_shortener_menu(settings: dict) -> InlineKeyboardMarkup:
    enabled = settings.get("shortener_enabled", False)
    toggle_text = "🔴 Disable Shortener" if enabled else "🟢 Enable Shortener"
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_text, callback_data="admin_short_toggle")],
        [
            InlineKeyboardButton("🌐 Set Shortener Site", callback_data="admin_short_set_url"),
            InlineKeyboardButton("🔑 Set API Key", callback_data="admin_short_set_api"),
        ],
        [
            InlineKeyboardButton("⏱ Access Duration", callback_data="admin_short_duration"),
            InlineKeyboardButton("📺 Tutorial Link", callback_data="admin_short_set_tutorial"),
        ],
        [
            InlineKeyboardButton("🧪 Test Shortener", callback_data="admin_short_test"),
            InlineKeyboardButton("🗑 Clear Tutorial", callback_data="admin_short_clear_tutorial"),
        ],
        [
            InlineKeyboardButton("🔄 Reset User Tokens", callback_data="admin_short_reset_tokens"),
            InlineKeyboardButton("🗑 Clear Shortener", callback_data="admin_short_clear"),
        ],
        [InlineKeyboardButton("🛡 Anti-Bypass Settings", callback_data="admin_antibypass")],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def admin_short_duration_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("verify_duration_seconds", 43200)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(21600, "6h"), callback_data="admin_short_dur:21600"),
            InlineKeyboardButton(_lbl(43200, "12h"), callback_data="admin_short_dur:43200"),
        ],
        [
            InlineKeyboardButton(_lbl(86400, "24h"), callback_data="admin_short_dur:86400"),
            InlineKeyboardButton(_lbl(172800, "48h"), callback_data="admin_short_dur:172800"),
        ],
        [InlineKeyboardButton("✏️ Custom Duration", callback_data="admin_short_dur_custom")],
        [InlineKeyboardButton("🔙 Back to Shortener", callback_data="admin_shortener")],
    ])


def admin_prem_days_menu(settings: dict) -> InlineKeyboardMarkup:
    current = settings.get("premium_default_days", 30)

    def _lbl(val: int, text: str) -> str:
        return f"✓ {text}" if current == val else text

    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(_lbl(30, "30 Days"), callback_data="admin_prem_days:30"),
            InlineKeyboardButton(_lbl(60, "60 Days"), callback_data="admin_prem_days:60"),
            InlineKeyboardButton(_lbl(90, "90 Days"), callback_data="admin_prem_days:90"),
        ],
        [
            InlineKeyboardButton(_lbl(180, "180 Days"), callback_data="admin_prem_days:180"),
            InlineKeyboardButton(_lbl(365, "365 Days"), callback_data="admin_prem_days:365"),
        ],
        [InlineKeyboardButton("✏️ Custom Days", callback_data="admin_prem_days_input")],
        [InlineKeyboardButton("🔙 Back to Time Limits", callback_data="admin_time_limits")],
    ])


def split_queue_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🗜 Extract Split Archive", callback_data="split_extract"),
            InlineKeyboardButton("🗑 Clear Queue", callback_data="split_clear"),
        ]
    ])


def admin_antibypass_menu(settings: dict) -> InlineKeyboardMarkup:
    enabled = settings.get("anti_bypass_enabled", True)
    min_sec = settings.get("min_verify_seconds", 25)
    max_strikes = settings.get("max_bypass_strikes", 5)
    toggle_text = "🟢 Anti-Bypass: ON" if enabled else "🔴 Anti-Bypass: OFF"

    def _tlbl(val: int, text: str) -> str:
        return f"✓ {text}" if min_sec == val else text

    def _slbl(val: int, text: str) -> str:
        return f"✓ {text}" if max_strikes == val else text

    return InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_text, callback_data="admin_ab_toggle")],
        [
            InlineKeyboardButton(_tlbl(15, "15s"), callback_data="admin_ab_time:15"),
            InlineKeyboardButton(_tlbl(25, "25s"), callback_data="admin_ab_time:25"),
            InlineKeyboardButton(_tlbl(30, "30s"), callback_data="admin_ab_time:30"),
            InlineKeyboardButton(_tlbl(45, "45s"), callback_data="admin_ab_time:45"),
        ],
        [InlineKeyboardButton("✏️ Custom Min Verify Time", callback_data="admin_ab_time_custom")],
        [
            InlineKeyboardButton(_slbl(3, "3 Strikes"), callback_data="admin_ab_strikes:3"),
            InlineKeyboardButton(_slbl(5, "5 Strikes"), callback_data="admin_ab_strikes:5"),
            InlineKeyboardButton(_slbl(10, "10 Strikes"), callback_data="admin_ab_strikes:10"),
        ],
        [InlineKeyboardButton("✏️ Custom Max Strikes", callback_data="admin_ab_strikes_custom")],
        [
            InlineKeyboardButton("🚫 Ban User", callback_data="admin_ban_user"),
            InlineKeyboardButton("✅ Unban User", callback_data="admin_unban_user"),
        ],
        [InlineKeyboardButton("🔙 Back to Admin Panel", callback_data="admin_back")],
    ])


def terms_accept_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ I Agree & Continue", callback_data="accept_terms")],
        [InlineKeyboardButton("❌ Decline", callback_data="decline_terms")],
    ])
