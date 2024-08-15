Как совершать коммиты в проект
==============================

Этот документ содержит инструкции по внесению изменений в проект, включая использование скрипта `format_and_lint.sh`, понимание механизма хуков коммитов Git и обеспечение успешного выполнения коммитов.

Запуск скрипта format_and_lint.sh
----------------------------------

Скрипт `format_and_lint.sh` является ключевым элементом для поддержания качества и единообразия кода в проекте. Он выполняет следующие действия:

- Форматирование кода Python с помощью Black.
- Линтинг кода Python с помощью Ruff.

Чтобы запустить скрипт, перейдите в корневой каталог репозитория и выполните:

.. code-block:: bash

   ./format_and_lint.sh

Цель скрипта
------------

- **Форматирование кода**: Обеспечивает соответствие всего кода Python единому стилю.
- **Линтинг**: Выявляет потенциальные проблемы в коде, такие как синтаксические ошибки, стилистические ошибки и другие распространенные ошибки программирования.

Понимание хуков коммитов Git
----------------------------

Хуки коммитов Git - это скрипты, которые автоматически выполняются до или после коммитов. В этом проекте используется хук pre-commit для запуска скрипта `format_and_lint.sh` перед каждым коммитом.

- **Pre-Commit Hook**: Гарантирует качество и консистенцию кода перед финализацией коммита.
- **Автоматическое выполнение**: Этот скрипт автоматически запускается при выполнении команды `git commit`.

Как успешно выполнить коммит
-----------------------------

1. **Подготовьте ваши изменения**: Используйте `git add`, чтобы добавить изменения, которые вы хотите закоммитить.
2. **Сделайте коммит**: Выполните `git commit`. Хук pre-commit автоматически запустит скрипт `format_and_lint.sh`.
3. **Устраните все проблемы**: Если скрипт сообщает о каких-либо проблемах, исправьте их, а затем попробуйте сделать коммит снова.
4. **Принудительный коммит (при необходимости)**: Если вам нужно обойти хук для конкретного коммита, используйте `git commit --no-verify`. Используйте это с осторожностью и только когда это абсолютно необходимо.

Помните, что поддержание высокого качества кода имеет решающее значение для поддержания и надежности проекта. Соблюдение этих рекомендаций поможет обеспечить плавный и эффективный процесс разработки.


Работа с LLM
------------

Для настройки и использования виртуального помощника необходимо выполнить следующие шаги:

(изначальная установка производилась с помощью UI, `используя статью <https://namrata23.medium.com/run-llms-locally-or-in-docker-with-ollama-ollama-webui-379029060324>`_)

- Добавить в существующий `docker-compose` файл еще один контейнер, полный `docker-compose` файл выглядит так:

.. code::

    version: '3'

    services:
      web:
        build: ./backend
        command: python manage.py runserver 0.0.0.0:8000
        env_file: .env.dependencies
        volumes:
          - ./README.md:/app/docs/README.md
          - ./backend:/app
        ports:
          - "8000:8000"
        depends_on:
          - db
        healthcheck:
          test: [ "CMD", "curl", "-f", "http://localhost:8000" ]
          interval: 30s
          timeout: 10s
          retries: 3
      db:
        image: ${POSTGRES_IMAGE:-postgres:15.2-alpine}
        restart: unless-stopped
        env_file: .env.dependencies
        ports:
          - "5432:5432"
      ollama-backend:
        image: ollama/ollama
        ports:
          - "11434:11434"
        volumes:
          - ./ollama:/root/.ollama
        restart: always
        container_name: ollama-backend

      open-webui:
        image: ghcr.io/open-webui/open-webui:${WEBUI_DOCKER_TAG-main}
        container_name: open-webui
        volumes:
          - webui-ollama-data:/app/backend/data
        depends_on:
          - ollama-backend
        ports:
          - ${OPEN_WEBUI_PORT-3000}:8080
        environment:
          - 'OLLAMA_BASE_URL=http://ollama-backend:11434'
          - 'WEBUI_SECRET_KEY='
        restart: unless-stopped

    volumes:
      webui-ollama-data:


- После команды `docker-compose -f docker-compose.dev.yml up` в браузере по адресу `http://localhost:3000` откроется UI для работы с LLM

- Используя UI описанного `в статье  <https://namrata23.medium.com/run-llms-locally-or-in-docker-with-ollama-ollama-webui-379029060324>`_ скачать модель можно выбрать любую модель `со страницы <https://ollama.com/library>`_

- После скачивания модели, она будет доступна в контейнере `ollama-backend` и можно убрать текущий UI из `docker-compose` файла


