terraform {
  required_version = ">= 1.5, < 2.0"
  required_providers {
    yandex = {
      source  = "yandex-cloud/yandex"
      version = "~> 0.140"
    }
  }
}

provider "yandex" {
  zone = var.zone
}

variable "zone" {
  type    = string
  default = "ru-central1-a"
}

variable "ssh_ipv4" {
  description = "Public IPv4 of the WSL client, without a CIDR suffix"
  type        = string
  validation {
    condition     = can(cidrnetmask("${var.ssh_ipv4}/32"))
    error_message = "Use a single IPv4 address."
  }
}

variable "extra_ssh_ipv4" {
  description = "Additional SSH client IPv4 addresses without CIDR suffixes"
  type        = list(string)
  default     = []
  validation {
    condition     = alltrue([for ip in var.extra_ssh_ipv4 : can(cidrnetmask("${ip}/32"))])
    error_message = "Use one IPv4 address per list element."
  }
}

variable "nodes" {
  type = map(object({ cores = number, memory = number }))
  default = {
    k8s-master = { cores = 2, memory = 4 }
    k8s-worker = { cores = 2, memory = 8 }
  }
}

data "yandex_compute_image" "ubuntu" {
  family = "ubuntu-2404-lts"
}

resource "yandex_vpc_network" "cluster" {
  name = "iac-network"
}

resource "yandex_vpc_subnet" "cluster" {
  name           = "iac-subnet"
  zone           = var.zone
  network_id     = yandex_vpc_network.cluster.id
  v4_cidr_blocks = ["10.42.10.0/24"]
}

resource "yandex_vpc_subnet" "worker" {
  name           = "iac-worker-subnet"
  zone           = "ru-central1-d"
  network_id     = yandex_vpc_network.cluster.id
  v4_cidr_blocks = ["10.42.11.0/24"]
}

resource "yandex_vpc_security_group" "cluster" {
  name       = "iac-nodes"
  network_id = yandex_vpc_network.cluster.id

  ingress {
    protocol       = "TCP"
    port           = 22
    v4_cidr_blocks = concat(["${var.ssh_ipv4}/32"], [for ip in var.extra_ssh_ipv4 : "${ip}/32"])
  }

  ingress {
    protocol = "ANY"
    v4_cidr_blocks = concat(
      yandex_vpc_subnet.cluster.v4_cidr_blocks,
      yandex_vpc_subnet.worker.v4_cidr_blocks
    )
  }

  egress {
    protocol       = "ANY"
    v4_cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "yandex_compute_instance" "node" {
  for_each                  = var.nodes
  name                      = each.key
  hostname                  = each.key
  zone                      = each.key == "k8s-master" ? var.zone : yandex_vpc_subnet.worker.zone
  platform_id               = "standard-v3"
  allow_stopping_for_update = true

  resources {
    cores  = each.value.cores
    memory = each.value.memory
  }

  boot_disk {
    initialize_params {
      image_id = data.yandex_compute_image.ubuntu.id
      size     = 20
      type     = "network-hdd"
    }
  }

  network_interface {
    subnet_id          = each.key == "k8s-master" ? yandex_vpc_subnet.cluster.id : yandex_vpc_subnet.worker.id
    nat                = true
    security_group_ids = [yandex_vpc_security_group.cluster.id]
  }

  metadata = {
    ssh-keys = "ubuntu:${trimspace(file(pathexpand("~/.ssh/iac_key.pub")))}"
  }

  lifecycle {
    ignore_changes = [boot_disk[0].initialize_params[0].image_id]
  }
}

output "nodes" {
  value = {
    for name, vm in yandex_compute_instance.node : name => {
      private_ip = vm.network_interface[0].ip_address
      public_ip  = vm.network_interface[0].nat_ip_address
      ssh        = "ssh -i ~/.ssh/iac_key ubuntu@${vm.network_interface[0].nat_ip_address}"
    }
  }
}
