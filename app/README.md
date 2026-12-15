## Шаг 4. Приложение на FastAPI

Сервис показывает версию приложения и имя хоста, который обработал запрос. При локальном запуске это имя машины в WSL. После развёртывания с настройками Kubernetes по умолчанию это имя Pod. Сервис не сохраняет данные между запросами, поэтому его можно запускать в нескольких экземплярах без общей базы данных.

### Запуск из корня iac-project в WSL

```bash
cd app
python3 -m venv ~/.venvs/iac-demo
source ~/.venvs/iac-demo/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Команды проверки.

```bash
curl -i http://127.0.0.1:8000/
echo
curl -i http://127.0.0.1:8000/health
echo
```