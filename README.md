# Bitbucket Repository Migration Tool

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Bitbucket](https://img.shields.io/badge/Bitbucket-API-blue.svg)](https://bitbucket.org/)
[![Git](https://img.shields.io/badge/Git-Required-orange.svg)](https://git-scm.com/)

## Language Navigation / Навигация по языкам

- [🇺🇸 English](#english)
- [🇷🇺 Русский](#русский)

---

## Table of Contents / Оглавление

### English
- [Overview](#overview)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Step-by-Step Setup Guide](#step-by-step-setup-guide)
- [Usage Examples](#usage-examples)
- [Command Line Options](#command-line-options)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)
- [Support](#support)

### Русский
- [Обзор](#обзор)
- [Возможности](#возможности)
- [Требования](#требования)
- [Установка](#установка)
- [Конфигурация](#конфигурация)
- [Пошаговое руководство по настройке](#пошаговое-руководство-по-настройке)
- [Примеры использования](#примеры-использования)
- [Параметры командной строки](#параметры-командной-строки)
- [Устранение неполадок](#устранение-неполадок)
- [Вклад в проект](#вклад-в-проект)
- [Лицензия](#лицензия)
- [Поддержка](#поддержка)

---

# English

## Overview

A powerful Python tool for migrating repositories between Bitbucket workspaces with complete history, branches, and tags preservation.

## Features

- ✅ **Complete Repository Migration**: Migrates entire repository history, all branches, and tags
- ✅ **Dual Authentication Support**: Works with both SSH keys and HTTPS with API tokens
- ✅ **Workspace-to-Workspace Transfer**: Seamlessly moves repositories between different Bitbucket workspaces
- ✅ **Project Assignment**: Automatically assigns migrated repositories to target projects
- ✅ **Comprehensive Verification**: Validates file integrity and repository structure after migration
- ✅ **Error Handling**: Robust error handling with detailed logging and recovery options
- ✅ **Dry Run Mode**: Preview operations before executing them
- ✅ **Batch Processing**: Migrate multiple repositories in a single operation

## Prerequisites

- Python 3.7 or higher
- Git installed and configured
- Bitbucket account with access to both source and destination workspaces
- API tokens or SSH keys for authentication

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/bitbucket-repo-migration.git
   cd bitbucket-repo-migration
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment:**
   ```bash
   cp env-template.py env.py
   # Edit env.py with your configuration
   ```

## Configuration

Edit `env.py` file with your Bitbucket credentials and workspace information:

```python
# Email addresses for both workspaces
EMAIL_ADDRESS_OLD = "your-email@old-workspace.com"
EMAIL_ADDRESS_NEW = "your-email@new-workspace.com"

# API Tokens for repository management operations
BITBUCKET_API_TOKEN_OLD = "your-api-token-for-old-workspace"
BITBUCKET_API_TOKEN_NEW = "your-api-token-for-new-workspace"

# App Passwords for Git operations (or use same API tokens)
BITBUCKET_APP_PASSWORD_OLD = "your-app-password-for-old-workspace"
BITBUCKET_APP_PASSWORD_NEW = "your-app-password-for-new-workspace"

# Workspace configuration
OLD_WORKSPACE = "source-workspace"
NEW_WORKSPACE = "destination-workspace"
TARGET_PROJECT_KEY = "PROJECT_KEY"  # Optional

# SSH Configuration (optional)
SSH_KEY_PATH_OLD = "~/.ssh/id_rsa"  # Path to SSH key for source workspace
SSH_KEY_PATH_NEW = "~/.ssh/id_rsa"  # Path to SSH key for destination workspace
```

## Step-by-Step Setup Guide

### Step 1: Get Bitbucket API Tokens

1. Go to [Bitbucket Settings](https://bitbucket.org/account/settings/)
2. Navigate to **App passwords** or **API tokens** (depending on your Bitbucket version)
3. Create a new token with the following permissions:
   - `Repositories: Read`
   - `Repositories: Write`
   - `Projects: Read` (optional, for project assignment)
4. Copy the generated token (starts with `ATATT` for API tokens)
5. Add it to your `env.py` file

### Step 2: Configure SSH Keys (Optional but Recommended)

1. Generate SSH keys if you don't have them:
   ```bash
   ssh-keygen -t rsa -b 4096 -C "your-email@example.com"
   ```

2. Add the public key to your Bitbucket account:
   - Go to [SSH Keys](https://bitbucket.org/account/settings/ssh-keys/)
   - Click **Add key**
   - Paste your public key content

3. Update `env.py` with the path to your private key:
   ```python
   SSH_KEY_PATH_OLD = "~/.ssh/id_rsa"
   SSH_KEY_PATH_NEW = "~/.ssh/id_rsa"
   ```

### Step 3: Test Your Configuration

```bash
python repo_migration.py --check-access
```

### Step 4: Run Migration

```bash
# Migrate all repositories
python repo_migration.py

# Migrate a specific repository
python repo_migration.py --migrate REPO_NAME

# Dry run (preview only)
python repo_migration.py --migrate REPO_NAME --dry-run
```

## Usage Examples

```bash
# Check access to both workspaces
python repo_migration.py --check-access

# Migrate all repositories from source to destination workspace
python repo_migration.py

# Migrate a specific repository
python repo_migration.py --migrate my-awesome-project

# Preview migration without actually migrating
python repo_migration.py --migrate my-awesome-project --dry-run

# Migrate with custom project assignment
python repo_migration.py --migrate my-awesome-project --project NEW_PROJECT_KEY
```

## Command Line Options

| Option | Description |
|--------|-------------|
| `--check-access` | Verify access to both workspaces |
| `--migrate REPO_NAME` | Migrate specific repository |
| `--dry-run` | Preview operations without executing |
| `--project PROJECT_KEY` | Assign migrated repository to specific project |
| `--help` | Show help message |

## Troubleshooting

### Common Issues

1. **Authentication Errors (403/401)**
   - Verify your API tokens are correct
   - Check token permissions include `Repositories: Read` and `Repositories: Write`
   - Ensure tokens are not expired

2. **SSH Key Issues**
   - Verify SSH key paths in `env.py`
   - Test SSH connection: `ssh -T git@bitbucket.org`
   - Ensure public key is added to Bitbucket account

3. **Repository Already Exists**
   - The tool will skip repositories that already exist in the destination
   - Use `--dry-run` to preview what will be migrated

4. **Network/Connection Issues**
   - Check your internet connection
   - Verify Bitbucket API is accessible
   - Try using HTTPS instead of SSH or vice versa

### Getting Help

- Check the logs for detailed error messages
- Use `--dry-run` to test your configuration
- Verify all credentials and permissions

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

If you encounter any issues or have questions, please:

1. Check the [Issues](https://github.com/yourusername/bitbucket-repo-migration/issues) page
2. Create a new issue with detailed information
3. Include your configuration (without sensitive data) and error logs

---

# Русский

## Обзор

Мощный Python инструмент для миграции репозиториев между воркспейсами Bitbucket с полным сохранением истории, веток и тегов.

## Возможности

- ✅ **Полная миграция репозиториев**: Мигрирует всю историю репозитория, все ветки и теги
- ✅ **Поддержка двойной аутентификации**: Работает как с SSH ключами, так и с HTTPS с API токенами
- ✅ **Передача между воркспейсами**: Бесшовно перемещает репозитории между разными воркспейсами Bitbucket
- ✅ **Назначение проектов**: Автоматически назначает мигрированные репозитории целевым проектам
- ✅ **Комплексная проверка**: Проверяет целостность файлов и структуру репозитория после миграции
- ✅ **Обработка ошибок**: Надежная обработка ошибок с подробным логированием и опциями восстановления
- ✅ **Режим предварительного просмотра**: Просмотр операций перед их выполнением
- ✅ **Пакетная обработка**: Миграция нескольких репозиториев в одной операции

## Требования

- Python 3.7 или выше
- Установленный и настроенный Git
- Аккаунт Bitbucket с доступом к исходному и целевому воркспейсам
- API токены или SSH ключи для аутентификации

## Установка

1. **Клонируйте репозиторий:**
   ```bash
   git clone https://github.com/yourusername/bitbucket-repo-migration.git
   cd bitbucket-repo-migration
   ```

2. **Создайте виртуальное окружение:**
   ```bash
   python -m venv venv
   source venv/bin/activate  # На Windows: venv\Scripts\activate
   ```

3. **Установите зависимости:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Настройте окружение:**
   ```bash
   cp env-template.py env.py
   # Отредактируйте env.py с вашей конфигурацией
   ```

## Конфигурация

Отредактируйте файл `env.py` с вашими учетными данными Bitbucket и информацией о воркспейсах:

```python
# Email адреса для обоих воркспейсов
EMAIL_ADDRESS_OLD = "your-email@old-workspace.com"
EMAIL_ADDRESS_NEW = "your-email@new-workspace.com"

# API токены для операций управления репозиториями
BITBUCKET_API_TOKEN_OLD = "your-api-token-for-old-workspace"
BITBUCKET_API_TOKEN_NEW = "your-api-token-for-new-workspace"

# App пароли для Git операций (или используйте те же API токены)
BITBUCKET_APP_PASSWORD_OLD = "your-app-password-for-old-workspace"
BITBUCKET_APP_PASSWORD_NEW = "your-app-password-for-new-workspace"

# Конфигурация воркспейсов
OLD_WORKSPACE = "source-workspace"
NEW_WORKSPACE = "destination-workspace"
TARGET_PROJECT_KEY = "PROJECT_KEY"  # Опционально

# SSH конфигурация (опционально)
SSH_KEY_PATH_OLD = "~/.ssh/id_rsa"  # Путь к SSH ключу для исходного воркспейса
SSH_KEY_PATH_NEW = "~/.ssh/id_rsa"  # Путь к SSH ключу для целевого воркспейса
```

## Пошаговое руководство по настройке

### Шаг 1: Получение API токенов Bitbucket

1. Перейдите в [Настройки Bitbucket](https://bitbucket.org/account/settings/)
2. Перейдите в **App passwords** или **API tokens** (в зависимости от версии Bitbucket)
3. Создайте новый токен со следующими разрешениями:
   - `Repositories: Read`
   - `Repositories: Write`
   - `Projects: Read` (опционально, для назначения проектов)
4. Скопируйте сгенерированный токен (начинается с `ATATT` для API токенов)
5. Добавьте его в файл `env.py`

### Шаг 2: Настройка SSH ключей (Опционально, но рекомендуется)

1. Сгенерируйте SSH ключи, если у вас их нет:
   ```bash
   ssh-keygen -t rsa -b 4096 -C "your-email@example.com"
   ```

2. Добавьте публичный ключ в ваш аккаунт Bitbucket:
   - Перейдите в [SSH Keys](https://bitbucket.org/account/settings/ssh-keys/)
   - Нажмите **Add key**
   - Вставьте содержимое вашего публичного ключа

3. Обновите `env.py` с путем к вашему приватному ключу:
   ```python
   SSH_KEY_PATH_OLD = "~/.ssh/id_rsa"
   SSH_KEY_PATH_NEW = "~/.ssh/id_rsa"
   ```

### Шаг 3: Тестирование конфигурации

```bash
python repo_migration.py --check-access
```

### Шаг 4: Запуск миграции

```bash
# Мигрировать все репозитории
python repo_migration.py

# Мигрировать конкретный репозиторий
python repo_migration.py --migrate REPO_NAME

# Предварительный просмотр (только просмотр)
python repo_migration.py --migrate REPO_NAME --dry-run
```

## Примеры использования

```bash
# Проверить доступ к обоим воркспейсам
python repo_migration.py --check-access

# Мигрировать все репозитории из исходного в целевой воркспейс
python repo_migration.py

# Мигрировать конкретный репозиторий
python repo_migration.py --migrate my-awesome-project

# Предварительный просмотр миграции без фактической миграции
python repo_migration.py --migrate my-awesome-project --dry-run

# Мигрировать с назначением пользовательского проекта
python repo_migration.py --migrate my-awesome-project --project NEW_PROJECT_KEY
```

## Параметры командной строки

| Параметр | Описание |
|----------|----------|
| `--check-access` | Проверить доступ к обоим воркспейсам |
| `--migrate REPO_NAME` | Мигрировать конкретный репозиторий |
| `--dry-run` | Предварительный просмотр операций без выполнения |
| `--project PROJECT_KEY` | Назначить мигрированный репозиторий конкретному проекту |
| `--help` | Показать справочное сообщение |

## Устранение неполадок

### Частые проблемы

1. **Ошибки аутентификации (403/401)**
   - Проверьте правильность ваших API токенов
   - Убедитесь, что разрешения токена включают `Repositories: Read` и `Repositories: Write`
   - Убедитесь, что токены не истекли

2. **Проблемы с SSH ключами**
   - Проверьте пути к SSH ключам в `env.py`
   - Протестируйте SSH соединение: `ssh -T git@bitbucket.org`
   - Убедитесь, что публичный ключ добавлен в аккаунт Bitbucket

3. **Репозиторий уже существует**
   - Инструмент пропустит репозитории, которые уже существуют в назначении
   - Используйте `--dry-run` для предварительного просмотра того, что будет мигрировано

4. **Проблемы с сетью/соединением**
   - Проверьте ваше интернет-соединение
   - Убедитесь, что API Bitbucket доступен
   - Попробуйте использовать HTTPS вместо SSH или наоборот

### Получение помощи

- Проверьте логи для подробных сообщений об ошибках
- Используйте `--dry-run` для тестирования вашей конфигурации
- Проверьте все учетные данные и разрешения

## Вклад в проект

Вклад в проект приветствуется! Пожалуйста, не стесняйтесь отправлять Pull Request.

1. Форкните репозиторий
2. Создайте вашу ветку функции (`git checkout -b feature/AmazingFeature`)
3. Зафиксируйте ваши изменения (`git commit -m 'Add some AmazingFeature'`)
4. Отправьте в ветку (`git push origin feature/AmazingFeature`)
5. Откройте Pull Request

## Лицензия

Этот проект лицензирован под лицензией MIT - см. файл [LICENSE](LICENSE) для подробностей.

## Поддержка

Если вы столкнулись с проблемами или у вас есть вопросы, пожалуйста:

1. Проверьте страницу [Issues](https://github.com/yourusername/bitbucket-repo-migration/issues)
2. Создайте новую проблему с подробной информацией
3. Включите вашу конфигурацию (без конфиденциальных данных) и логи ошибок

---

**Made with ❤️ for the Bitbucket community / Сделано с ❤️ для сообщества Bitbucket**