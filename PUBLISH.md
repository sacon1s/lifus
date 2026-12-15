# Инструкция по публикации на GitHub

## 1. Создание репозитория на GitHub

1. Перейди на https://github.com/new
2. Name: `lifus`
3. Description: `Linux Bootable USB Creator - A port of Rufus for Linux`
4. Public/Private: Public
5. НЕ создавай README, .gitignore, LICENSE (они уже есть)
6. Нажми "Create repository"

## 2. Push на GitHub

```bash
cd /run/media/sacon1s/cca9eced-7410-4fe8-9424-f492697b364f/rufus-linux

# Добавь remote (замени username на свой GitHub username)
git remote add origin https://github.com/username/lifus.git

# Push на GitHub
git push -u origin main
```

## 3. Настройка GitHub Actions

CI уже настроен! При каждом push будет автоматически:
- Проверка кода на разных версиях Python (3.8-3.12)
- Линтинг с ruff
- Тест импортов

## 4. Release (опционально)

Для создания релиза:

```bash
# Создай тег
git tag -a v0.1.0 -m "Initial release: Lifus v0.1.0"

# Push тега
git push origin v0.1.0
```

Или создай релиз через GitHub UI:
- Releases → Draft a new release → Tag: v0.1.0

## 5. Скриншоты для README

Сделай скриншоты программы:
- Тёмная тема
- Светлая тема
- Диалог Device Health
- Диалог Statistics
- Диалог Download

Добавь в папку `assets/screenshots/` и обнови README.md

## 6. Дополнительные файлы (опционально)

Можешь добавить:
- `CHANGELOG.md` - история изменений
- `CONTRIBUTING.md` - правила для контрибьюторов
- `CODE_OF_CONDUCT.md` - кодекс поведения
- `.github/ISSUE_TEMPLATE/` - шаблоны для issues
- `.github/PULL_REQUEST_TEMPLATE.md` - шаблон для PR

## 7. Лицензия

Уже есть GPL-3.0 в LICENSE. Можешь изменить на:
- MIT - более разрешительная
- Apache 2.0 - с патентной защитой
- GPL-3.0 - copyleft (текущая)

## 8. PyPI публикация (опционально)

Для публикации в PyPI:

```bash
# Установка twine
pip install twine

# Сборка пакета
python -m build

# Загрузка на PyPI
twine upload dist/*
```

Требует аккаунт на https://pypi.org/

## Готово!

После push репозиторий будет доступен по адресу:
https://github.com/username/lifus
