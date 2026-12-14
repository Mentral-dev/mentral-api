<p align="center">
  <img src="./assets/banner.png" alt="Mentral API Banner" width="100%">
</p>

<h1 align="center">Mentral API >_</h1>
<p align="center"><b>Official Python SDK for Mentral ID</b></p>
<p align="center">
  A lightweight Python library for user management, role-based access control and global moderation.
</p>
<p align="center">
  Developed by <b>Mentral.dev Studio</b>
</p>

<div align="center">

![Version](https://img.shields.io/badge/version-1.4.0-FF7900?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-FF7900?style=for-the-badge)
![PyPI](https://img.shields.io/pypi/v/mentral-api?style=for-the-badge&logo=pypi&logoColor=white)

[Overview](#overview) •
[Installation](#installation) •
[Quick Start](#quick-start) •
[API Reference](#api-reference) •
[Security](#security) •
[Migration](#migration)

</div>

---

## Overview

**Mentral API** is the official Python SDK for interacting with the Mentral ID infrastructure.

It provides developers with a simple interface for integrating centralized user management, authentication, permissions and moderation into their Telegram bots and Python projects.

### Features

- User profiles and Mentral ID integration
- Role-based access control
- Permission and level verification
- Telegram bot integration
- Scoped API keys
- Global bans and access restrictions
- Bot activity management
- Backward compatibility with OpenBot API
- Lightweight and easy-to-use Python interface

---

## Installation

Install Mentral API using pip:

```bash
pip install mentral-api
```

Alternatively, install directly from the local source directory:

```bash
python -m pip install .
```

### Requirements

- Python 3.10 or newer
- A valid Mentral API key
- Access to a compatible Mentral API server

For Telegram bot integration, install pyTelegramBotAPI:

```bash
pip install pyTelegramBotAPI
```

---

## Quick Start

### Basic initialization

```python
import os
from mentral_api import MentralAPI

mentral = MentralAPI(
    api_key=os.environ["MENTRAL_API_KEY"]
)
```

### Telegram bot integration

```python
import os
import telebot
from mentral_api import MentralAPI

bot = telebot.TeleBot(
    os.environ["TELEGRAM_BOT_TOKEN"]
)

mentral = MentralAPI(
    api_key=os.environ["MENTRAL_API_KEY"],
    bot=bot
)


@bot.message_handler(commands=["start"])
@mentral.check_level("tester", level=2)
@mentral.check_level("developer", level=2)
def start(message):
    bot.reply_to(message, "✅ Доступ разрешён!")


bot.infinity_polling()
```

Stacked `check_level` decorators grant access when
at least one of the specified roles and its required
permission level matches.

---

## Access Control

Mentral API supports role-based permission checks
with minimum access levels.

### Multiple roles

```python
if not mentral.check_access(
    message.from_user.id,
    ("developer", "tester", "admin", "owner"),
    level=1,
):
    bot.reply_to(message, "⛔ Недостаточно прав!")
    return
```

Access is granted when:

- The user has one of the specified roles.
- The user's level meets the minimum requirement.

Role matching is exact. The `owner` role does not
automatically bypass restrictions unless explicitly
included.

The original `check_access(user_id)` method remains
supported and delegates to the server's general policy.

---

## API Reference

### User management

| Method | Description |
| :--- | :--- |
| `get_user(user_id)` | Retrieve user information |
| `get_status(user_id)` | Retrieve the user's role |
| `get_level(user_id)` | Retrieve the user's access level |
| `get_id(user_id)` | Retrieve Mentral ID information |
| `get_user_level(user_id)` | Retrieve the user's level |
| `get_active_bots(user_id)` | Retrieve active bots |
| `get_developers_count()` | Retrieve the developer count |

### Permissions

| Method | Description |
| :--- | :--- |
| `has_level(id, role, level)` | Verify a role and minimum level |
| `check_level(role, level)` | Role-based access decorator |
| `check_access(user_id)` | Check general access |
| `require_access()` | Require access for a handler |
| `is_dev_or_owner(user_id)` | Check developer or owner status |
| `check_dev_tester_level()` | Verify developer or tester level |

The `ROLE` and `LEVEL` mappings are also available
for compatibility with existing bot implementations.

---

## Global Moderation

Introduced in version **1.3.0**.

Mentral API provides centralized moderation through
the global punishment registry.

### Read operations

| Method | Description |
| :--- | :--- |
| `get_global_ban(user_id)` | Retrieve global ban information |
| `is_globally_banned(user_id)` | Check global ban status |
| `is_globally_hard_banned(user_id)` | Check global hard ban status |
| `check_global_access(user_id, action)` | Verify access to an action |

### Administrative operations

| Method | Description |
| :--- | :--- |
| `global_ban()` | Apply a global ban |
| `global_hard_ban()` | Apply a global hard ban |
| `global_unban()` | Remove a global ban |
| `global_unhard_ban()` | Remove a global hard ban |

Administrative moderation operations require
a staff-scoped API key associated with a
server-verified actor.

```python
mentral.global_ban(
    user_id,
    "7d",
    "Violation of community rules",
    actor_id=actor
)
```

Local bot handlers must enforce `check_global_access`
for the relevant actions.

---

## API Key Permissions

Mentral API supports restricted permissions for
different types of operations.

| Operation | Required authorization |
| :--- | :--- |
| Reading user information | Valid API key |
| Checking roles and levels | Valid API key |
| Registering bot activity | `bot_write` scope |
| Creating Mentral ID profiles | `bot_write` scope |
| Updating biographies | Administrator credentials |
| Changing user roles | Administrator credentials |
| Toggling developer mode | Administrator credentials |
| Managing global bans | Staff-scoped key and verified actor |

### Trusted bot operations

```python
mentral.register_bot_activity(user_id, bot_name)

mentral.create_id(
    user_id,
    name,
    emoji=None
)
```

These operations require a trusted bot API key
with the `bot_write` scope.

Ordinary API keys remain read-only.

---

## Environment Variables

Store credentials in environment variables instead
of including them directly in your source code.

| Variable | Purpose |
| :--- | :--- |
| `MENTRAL_API_KEY` | Standard API credentials |
| `MENTRAL_ADMIN_API_KEY` | Administrator credentials |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token |

Administrator credentials can also be provided
through the `admin_key` argument.

---

## Security

> [!IMPORTANT]
> API keys are confidential credentials. Never publish
> them in source code, Git repositories or public logs.

- Store credentials in environment variables.
- Never distribute administrator keys.
- Use the minimum required permissions.
- Keep server-side management tools private.
- Revoke compromised API keys.

API key issuance is intentionally restricted
to authorized server administrators.

The public Python SDK does not include server-side
key generation or infrastructure management tools.

---

## Server Compatibility

Some features require a compatible server deployment,
including updated API key management, additional
endpoints and registered extension routers.

Server-side components are maintained separately
from the public Python SDK.

The following files are not distributed as part
of this source archive:

- Server deployment tools
- Server key management utilities
- Private databases
- Administrative infrastructure

Contact your Mentral API server administrator
for deployment and compatibility information.

---

## Migration

### Migrating from OpenBot API

Mentral API 1.4.0 introduces the new branding
of Mentral.dev Studio.

| Legacy | Current |
| :--- | :--- |
| `openbot-api` | `mentral-api` |
| `openbot_api` | `mentral_api` |
| `OpenbotAPI` | `MentralAPI` |
| `OpenbotID` | `MentralID` |
| `OPENBOT_API_KEY` | `MENTRAL_API_KEY` |
| `OPENBOT_ADMIN_API_KEY` | `MENTRAL_ADMIN_API_KEY` |

Update your installation:

```bash
pip install mentral-api
```

Update your imports:

```python
from mentral_api import MentralAPI
```

Existing API URLs, endpoints, request payloads
and permissions remain unchanged.

Legacy environment variables are supported as
fallback options. New `MENTRAL_` variables
take precedence.

Legacy class names remain available as aliases
inside the new module. The original import path
requires the original OpenBot package.

---

## Changelog

### Version 1.4.0

- Rebranded OpenBot API to Mentral API.
- Introduced the `mentral_api` package.
- Introduced Mentral API class names.
- Added support for `MENTRAL_` environment variables.
- Preserved backward compatibility.

### Version 1.3.0

- Global punishment API.
- Global access verification.
- Centralized moderation operations.

### Version 1.2.0

- Legacy bot compatibility.
- Trusted bot operations.
- Extended user management methods.

---

## Development

Clone the repository:

```bash
git clone https://github.com/Mentral-dev/mentral-api.git
cd mentral-api
```

Install the project locally:

```bash
python -m pip install -e .
```

Run tests:

```bash
python -m pytest
```

Build the package:

```bash
python -m build
```

---

## License

Mentral API is distributed under the **MIT License**.

See the [LICENSE](LICENSE) file for details.

---

<div align="center">

## Mentral.dev Studio >_

**Code. Create. Innovate.**

Independent software development studio.

Building bots, applications, games, AI projects
and developer tools.

[GitHub](https://github.com/Mentral-dev) •
[PyPI](https://pypi.org/project/mentral-api/)

Copyright © 2026 Mentral.dev Studio

</div>