---
title: The Hours Are the Product
slug: hours-not-tools
summary: BlackKnightController is not a new installer. It blends tools you already have and keeps a spine of knowledge next to them. That is what changes human hours, not the brand on the playbook.
tags: [services, think-tank, blackknightcontroller, lab, aiops]
theme_variant: auzietek
status: draft
promote_later: micro-blog/content/posts/public-lanes/
do_not_publish: true
seo_title: Why a knowledge spine beats another automation tool
seo_description: Auzietek's lab weekend showed that AI plus Ansible, AI plus BlackKnightController, and unaided human ops spend hours differently once the work is a migration path, not a first kubelet.
---

HOLD. Draft for a later Auzietek / micro-blog piece. Not a content-canary
payload. Do not sync to lab or beta until someone promotes it.

This is also operator mindset: the next session should read this before
inventing a fourth pipeline.

## What BKC actually is

BlackKnightController is not a new class of software.

It is PXE, Ansible-shaped host work, kubectl, Compose, Clonezilla, a run
ledger, and a folder next to each lane that says *which of those to use on
which box*. Ansible still runs. The spine is the part that remembers the
box.

## A weekend, in hours we actually spent

On 5–6 September 2026 the OpenShift / leave-the-hypervisor cut used about
**two human hours** of paired work, AI in the loop:

- half an hour at night: clone a Trixie box, strip the leftover CRM,
  host-prep, prove the container runtime with a tiny Swarm service;
- about an hour the next morning: fix lab login drift, stand a kube API
  on the existing kube1 name, record the landmines, name the first real
  app, and lock the migration split.

That is not a finished migration. It is enough to **build the first
version of the path**.

The path is a compose of work BKC already had: the small-office foobar
recipe, the proven Trixie PXE lane, the rx-demo deploy/redeploy/undeploy
loop, and host-prep that already has an Ansible side path.

## Three clocks

Unaided human ops is still the safest hand on a disk wipe. It is also
the only clock that *creates* a spine unless someone writes the
fragments down.

AI plus Ansible is faster to a single Ready node. It spends the next
session re-deriving which address belongs to which physical box, which
VM must never be cloned, and whether the CRM is a disk or a Deployment.

AI plus BKC can run Ansible. The token and hour shift is not "BKC
instead of Ansible." It is whether the model opens the spine before it
opens a new playbook. Waste is ceremony: a pipeline file whose actions
the executor cannot run. Spend is justified when the next cut does not
re-learn the landmines.

The **path** was a couple of hours because the tools were already in
the blend. Finishing is not a green-field rebuild either. Effort ranks
the other way from "scary metal last":

```text
last, small     Debian on server2
                same R630 class as server1
                proven Trixie PXE, minimal rework

medium          OpenShift / kube deploy pattern
                well documented
                existing rx-demo apply -k loop

small           ESXi filesystem -> OpenShift
                services are already config-as-code
                no VM converter

theoretical     a database move, if one even needs to move
```

Metal is last because it is a rerun, not because it is the hard part.

## The leave-the-hypervisor split, in one breath

Do not convert VMs.

Apps that are already Apache/PHP on a Trixie clone become a namespace
and pods. Desktops stay full VMs; the hypervisor model changes later.
After a workstation personalize proves good, Clonezilla is the dumb
second-box path. Not AI. Not the kube nodes. Not the CRM disk.

The first real Kubernetes workload on the new API is the app BKC
already knows how to deploy, smoke, observe, and take down. Do not
write it again. The guest filesystems are not the project. The
deploy pattern is.

## Why this is a public story later

The half-hour lab rebuild article was about repeatable metal.

This one is about **repeatable judgment**. Small teams do not lose
weeks on kubeadm. They lose weeks on the wrong target, the wrong class
of workload, and a tool that cannot remember why last time worked.

Promote when the first path has been run once without a chat
transcript as the source of truth.
