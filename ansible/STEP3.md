# Шаг 3. Kubernetes на двух виртуальных машинах

## Запуск

```bash
bash ansible/step3.sh syntax
bash ansible/step3.sh prepare
bash ansible/step3.sh cluster
bash ansible/step3.sh users
```

## Диагностика

На master под ubuntu:

```bash
sudo kubectl --kubeconfig=/etc/kubernetes/admin.conf get nodes -o wide
sudo kubectl --kubeconfig=/etc/kubernetes/admin.conf get pods -A
sudo -iu developer kubectl get nodes
sudo -iu admin kubectl get pods -n default
```