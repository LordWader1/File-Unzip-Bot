<div align="center">

<!-- Header Banner (SVG with built-in CSS gradient & animation) -->
<img src="https://capsule-render.vercel.app/api?type=waving&color=0:0F172A,50:0F766E,100:10B981&height=210&section=header&text=ZIP%20Extractor%20Bot&fontSize=50&fontColor=ffffff&fontAlignY=38&desc=Download.%20Extract%20in%20a%20Sandbox.%20Auto-Upload%20Media%20up%20to%202GB.&descAlignY=62&descSize=16&animation=fadeIn" width="100%" alt="ZIP Extractor Bot Banner" />

<br/>

<!-- Tech Stack Badges -->
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Pyrogram](https://img.shields.io/badge/Pyrogram-2GB%20MTProto-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://telegram.org/)
[![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?style=for-the-badge&logo=mongodb&logoColor=white)](https://www.mongodb.com/)
[![Heroku](https://img.shields.io/badge/Deploy-Heroku-430098?style=for-the-badge&logo=heroku&logoColor=white)](https://www.heroku.com/)

<!-- Dynamic GitHub Repo Stats Badges -->
[![GitHub Stars](https://img.shields.io/github/stars/LordWader1/File-Unzip-Bot?style=for-the-badge&logo=github&color=F59E0B)](https://github.com/LordWader1/File-Unzip-Bot/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/LordWader1/File-Unzip-Bot?style=for-the-badge&logo=github&color=3B82F6)](https://github.com/LordWader1/File-Unzip-Bot/network/members)
[![GitHub Issues](https://img.shields.io/github/issues/LordWader1/File-Unzip-Bot?style=for-the-badge&logo=github&color=EF4444)](https://github.com/LordWader1/File-Unzip-Bot/issues)
[![GitHub License](https://img.shields.io/github/license/LordWader1/File-Unzip-Bot?style=for-the-badge&color=10B981)](https://github.com/LordWader1/File-Unzip-Bot/blob/main/LICENSE)

<p>
  <strong>A high-efficiency Telegram bot that downloads ZIP and split archives, extracts them inside a secure sandbox, detects media files, and uploads them automatically.</strong>
</p>

<a href="https://heroku.com/deploy?template=https://github.com/LordWader1/File-Unzip-Bot">
  <img src="https://www.herokucdn.com/deploy/button.svg" alt="Deploy to Heroku" height="40" />
</a>

<br/><br/>

<p>
  <a href="#-extraction-pipeline">Pipeline</a> •
  <a href="#-key-features">Features</a> •
  <a href="#%EF%B8%8F-admin-panel">Admin Panel</a> •
  <a href="#%EF%B8%8F-deployment-on-heroku">Deploy</a> •
  <a href="#-environment-variables">Config</a> •
  <a href="#-database-setup">Database</a>
</p>

</div>

---

## ⚡ Extraction Pipeline

```mermaid
flowchart LR
    A["📦 User Sends Archive<br/>.zip · .zip.001 · .z01 + .zip"] --> B["🛡️ Access Checks<br/>/terms · Force-Sub · Shortener & Anti-Bypass"]
    B --> C["⬇️ MTProto Download<br/>Up to 2GB · Live Progress Bar"]
    C --> D["🔒 Sandboxed Extraction<br/>ZIP &amp; Split Unzip · Path Traversal Guard"]
    D --> E["🎞️ Media Detection & Upload<br/>Video · Audio · Images · Docs"]
    E --> F["🧹 Persistent Auto-Delete<br/>Input ZIP (5m) · Results (12h) · Temp Cleanup"]
```

---

## ✨ Key Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>📦 High File Limits &amp; Split ZIPs</h3>
      Built with <strong>Pyrogram</strong> to support Telegram's full <strong>2 GB</strong> file limit. Extracts both standard <code>.zip</code> archives and multi-part split archives (<code>.zip.001</code>, <code>.zip.002</code>, … or <code>.z01</code> + <code>.zip</code>).
    </td>
    <td width="50%" valign="top">
      <h3>📊 Real-Time Progress Tracking</h3>
      Live upload and download progress bars keep users informed through large transfers and multi-file media uploads (Video, Audio, Images, and Documents).
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🔒 Sandboxed Security &amp; <code>/terms</code></h3>
      Protects against path traversal attacks, automatically wipes temporary files after processing, and enforces a mandatory first-time <kbd>/terms</kbd> agreement making uploaders solely responsible for submitted content.
    </td>
    <td width="50%" valign="top">
      <h3>💎 Free &amp; Premium Membership</h3>
      <strong>Free users</strong> get unlimited extractions (with 12-hour shortener verification when enabled) and full split-archive support. <strong>Premium users</strong> get ad-free, instant unlimited access without shortener checks (30, 60+ days).
    </td>
  </tr>
</table>

---

## 🛠️ Admin Panel (`/admin`)

Manage limits, monetization, retention, and moderation live from Telegram without redeploying:

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>📈 Stats &amp; Premium Management</h4>
      View live user and ZIP extraction stats, add or remove premium users, and customize the default premium duration.
    </td>
    <td width="50%" valign="top">
      <h4>🎛️ Free User Limits</h4>
      Dynamically adjust free daily ZIP limits (presets, custom, disable, or unlimited), cap max file size (MB), and reset today's free quotas.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>📢 Force Subscribe</h4>
      Toggle mandatory channel subscription, set channels via <code>@username</code>, channel ID, or forwarded post, and configure custom invite links for private channels.
    </td>
    <td width="50%" valign="top">
      <h4>🧹 Dual Auto-Delete Timers</h4>
      Independently toggle and configure timers for user-sent input ZIPs (default <code>5 min</code>) and bot-uploaded extracted files (default <code>12 hours</code>), persisted across restarts.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>⏱️ Time Limits Management</h4>
      Configure auto-delete delays, free user cooldowns between ZIPs, verification token duration, and default premium length in one place.
    </td>
    <td width="50%" valign="top">
      <h4>🔗 Shortener &amp; Token Verification</h4>
      Require free users to verify via your URL shortener to unlock bot access (default <code>12 hours</code>), with built-in API testing, custom durations, and tutorial link support.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>🛡️ Anti-Bypass &amp; Ban System</h4>
      Rejects abnormally fast shortener verifications, silently warns and regenerates a fresh link, auto-bans repeat offenders (default <code>5</code> strikes), alerts admins, and supports <kbd>/ban</kbd> / <kbd>/unban</kbd>.
    </td>
    <td width="50%" valign="top">
      <h4>📣 Interactive Broadcast</h4>
      Send text or rich media broadcasts to all users directly from the admin panel or via the <kbd>/broadcast</kbd> command.
    </td>
  </tr>
  <tr>
    <td colspan="2" valign="top">
      <h4>📦 Split &amp; Auto-Split Limits</h4>
      Toggle split archives globally, adjust free and premium daily split quotas, raise combined split archive total limits (beyond 2 GB up to 1 TB or Unlimited), cap max parts per queue and queue inactivity timeouts, limit global concurrent tasks, and configure streaming Auto-Split for extracted files larger than 2 GB (default <code>1900 MB</code> chunks).
    </td>
  </tr>
</table>

---

## ☁️ Deployment on Heroku

### Option A: One-Click Deploy
Click below to deploy directly via `app.json`, then switch off `web` and enable `worker` in the **Resources** tab:

<p align="left">
  <a href="https://heroku.com/deploy?template=https://github.com/LordWader1/File-Unzip-Bot">
    <img src="https://www.herokucdn.com/deploy/button.svg" alt="Deploy to Heroku" />
  </a>
</p>

### Option B: Manual GitHub Connect
1. **Fork or Clone** this repository to your GitHub account.
2. Open the [Heroku Dashboard](https://dashboard.heroku.com/) and create a new app.
3. In the **Deploy** tab, connect your GitHub repository.
4. Go to **Settings → Reveal Config Vars** and add the environment variables listed below.
5. In the **Resources** tab, turn **off** `web` and turn **on** `worker`.
6. Return to the **Deploy** tab and click **Deploy Branch**.

---

## 🔐 Environment Variables

### Core & Branding
| Variable | Default | Description |
|---|:---:|---|
| `API_ID` | `Required` | Telegram API ID from [my.telegram.org](https://my.telegram.org) |
| `API_HASH` | `Required` | Telegram API Hash from [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` | `Required` | Bot Token from [@BotFather](https://t.me/BotFather) |
| `MONGO_URI` | `Required` | MongoDB Atlas connection string |
| `DATABASE_NAME` | `zipextractor` | Name of your MongoDB database |
| `ADMIN_IDS` | `Required` | Comma-separated Admin Telegram IDs (e.g. `12345,67890`) |
| `OWNER_USERNAME` | `@Im_MrDoom` | Owner Telegram username |
| `CHANNEL_USERNAME` | `@Doom_bots` | Official updates channel username |

### Quotas, Limits & Force Subscribe
| Variable | Default | Description |
|---|:---:|---|
| `MAX_FILE_SIZE_MB` | `2000` | Default max ZIP size in MB |
| `FREE_DAILY_LIMIT` | `-1` | Free daily ZIP limit (`-1` = unlimited, `0` = disabled) |
| `FREE_COOLDOWN_SECONDS` | `0` | Default cooldown in seconds between ZIPs for free users |
| `PREMIUM_DAILY_LIMIT` | `0` | Premium daily ZIP limit (`0` = unlimited) |
| `PREMIUM_DEFAULT_DAYS` | `30` | Default duration in days for `/addpremium` |
| `TIMEZONE` | `Asia/Kolkata` | Timezone for midnight quota resets |
| `FORCE_SUB_ENABLED` | `false` | Initial Force Subscribe toggle (`true` / `false`) |
| `FORCE_SUB_CHANNEL` | `@Doom_bots` | Force Subscribe channel `@username` or `-100...` ID |
| `FORCE_SUB_INVITE_LINK` | — | Optional custom invite link for private channels |

### Auto-Delete, Shortener & Anti-Bypass
| Variable | Default | Description |
|---|:---:|---|
| `AUTO_DELETE_ENABLED` | `true` | Auto-delete bot-uploaded result files (`true` / `false`) |
| `AUTO_DELETE_TIME` | `43200` | Result files auto-delete delay in seconds (`43200` = 12 hours) |
| `USER_AUTO_DELETE_ENABLED` | `true` | Auto-delete user-sent input ZIPs (`true` / `false`) |
| `USER_AUTO_DELETE_TIME` | `300` | User input ZIP auto-delete delay in seconds (`300` = 5 minutes) |
| `SHORTENER_ENABLED` | `false` | Enable shortener verification for free users (`true` / `false`) |
| `SHORTENER_URL` | — | Shortener domain or API URL (e.g. `shrinkme.io`) |
| `SHORTENER_API` | — | API key from your shortener account |
| `VERIFY_DURATION_SECONDS` | `43200` | Access token validity in seconds (`43200` = 12 hours) |
| `VERIFY_TUTORIAL_URL` | — | Optional "How to Verify" tutorial link shown to users |
| `ANTI_BYPASS_ENABLED` | `true` | Enable minimum-time anti-bypass protection (`true` / `false`) |
| `MIN_VERIFY_SECONDS` | `25` | Minimum seconds required to complete shortlink verification |
| `MAX_BYPASS_STRIKES` | `5` | Bypass attempts before automatic permanent ban |
| `SPLIT_ENABLED` | `true` | Enable split archive processing globally (`true` / `false`) |
| `SPLIT_FREE_DAILY_LIMIT` | `-1` | Free daily split archive limit (`-1` = unlimited, `0` = disabled) |
| `SPLIT_PREMIUM_DAILY_LIMIT` | `0` | Premium daily split archive limit (`0` = unlimited) |
| `SPLIT_FREE_MAX_TOTAL_MB` | `10240` | Combined split archive total limit in MB for free users (`0` = unlimited) |
| `SPLIT_PREMIUM_MAX_TOTAL_MB` | `0` | Combined split archive total limit in MB for premium users (`0` = unlimited) |
| `SPLIT_MAX_PARTS` | `50` | Max parts allowed per split archive queue (`0` = unlimited) |
| `SPLIT_QUEUE_TIMEOUT_SECONDS` | `3600` | Split queue inactivity expiry in seconds (`0` = never expire) |
| `MAX_CONCURRENT_TASKS` | `0` | Max simultaneous tasks across all users (`0` = unlimited) |
| `AUTO_SPLIT_ENABLED` | `true` | Auto-split extracted files larger than `AUTO_SPLIT_CHUNK_MB` (`true` / `false`) |
| `AUTO_SPLIT_CHUNK_MB` | `1900` | Auto-split chunk size in MB (`10`–`2000`; `1900` stays safely below 2 GB) |

> [!CAUTION]
> Never commit `.env`, `*.session` files, bot tokens, or MongoDB credentials to Git.

---

## 🍃 Database Setup

<details open>
<summary><strong>MongoDB Atlas Quick-Start (5 Steps)</strong></summary>

1. Sign in to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas) and create a **Free Cluster**.
2. Open **Database Access** and create a database user with a strong password.
3. Open **Network Access** and allow access from anywhere (`0.0.0.0/0`) for Heroku's dynamic IPs.
4. Click **Connect → Drivers** and copy your SRV connection string.
5. Paste the connection string into Heroku's `MONGO_URI` Config Var.

</details>

<div align="center">

<br/>

<sub><strong>ZIP Extractor Bot</strong> · Maintained by <a href="https://t.me/Im_MrDoom">@Im_MrDoom</a> · Updates on <a href="https://t.me/Doom_bots">@Doom_bots</a></sub>

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:10B981,50:0F766E,100:0F172A&height=100&section=footer" width="100%" alt="Footer Wave" />

</div>
