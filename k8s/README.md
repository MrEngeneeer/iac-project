## Шаг 6. Развёртывание FastAPI

| Команда | Действие |
|---|---|
| `python3 step6.py check` | Проверка локального образа и серверная проверка YAML без сохранения ресурсов |
| `python3 step6.py` | Проверка, применение манифестов, ожидание готовности и HTTP-запросы |
| `python3 step6.py status` | Повторная проверка Deployment, Pod и Service без развёртывания |
| `python3 step6.py tunnel` | Локальный доступ через SSH на http://127.0.0.1:18080/docs до нажатия Ctrl+C |

Для диагностики на worker после входа через `sudo -iu admin`:

```bash
kubectl -n default get deployment/iac-demo service/iac-demo
kubectl -n default get pods -l app=iac-demo -o wide
kubectl -n default describe pods -l app=iac-demo
kubectl -n default logs -l app=iac-demo --tail=15
```
