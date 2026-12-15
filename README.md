# FastAPI в Kubernetes на Yandex Cloud

Команды выполняются из корня проекта в WSL. Для запуска нужны настроенный Yandex Cloud CLI (`yc init`), Terraform, Ansible, Python 3, curl и OpenSSH с ключом `~/.ssh/iac_key` и его публичной частью `iac_key.pub`.

## Первое развёртывание

| Команда | Действие |
|---|---|
| `bash plan.sh` | Проверяет конфигурацию Terraform и сохраняет план изменений |
| `bash terraform_deploy.sh` | Применяет сохранённый план без повторного подтверждения. Перед запуском проверь план |
| `terraform -chdir=terraform output nodes` | Показывает адреса обеих ВМ и команды SSH |

Перед запуском Ansible надо подключиться по SSH к каждой ВМ, сверить отпечатки ключей и выйти командой `exit`.

| Команда | Действие |
|---|---|
| `ansible-playbook -i localhost, ansible/step2.yml` | Обновляет пакеты, устанавливает Docker и создаёт пользователей developer и admin |
| `bash ansible/step3.sh all` | Подготавливает узлы, создаёт кластер и настраивает права пользователей |
| `python3 step5.py` | Собирает образ на worker и проверяет приложение во временном контейнере |
| `python3 step6.py check` | Проверяет образ и манифесты без изменения кластера |
| `python3 step6.py` | Развёртывает три реплики FastAPI и проверяет доступность сервиса |

Если Ansible на шаге 2 сообщает о необходимости перезагрузки, нужно перезагрузить указанные ВМ до шага 3.

## Управление стендом

| Команда | Действие |
|---|---|
| `bash start_ycloud.sh` | Запускает ВМ и обновляет адреса в состоянии Terraform после подтверждения |
| `python3 step6.py status` | Проверяет три Pod и Service без повторного развёртывания |
| `python3 step6.py tunnel` | Открывает доступ к [Swagger UI](http://127.0.0.1:18080/docs) через SSH до нажатия Ctrl+C |
| `bash stop_ycloud.sh` | Останавливает обе ВМ |

## Подробные инструкции

[Настройка Kubernetes](ansible/STEP3.md) · [Локальный запуск FastAPI](app/README.md) · [Диагностика приложения](k8s/README.md)
