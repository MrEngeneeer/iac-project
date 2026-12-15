#!/usr/bin/env bash

yc compute instance stop k8s-worker
yc compute instance stop k8s-master

yc compute instance list