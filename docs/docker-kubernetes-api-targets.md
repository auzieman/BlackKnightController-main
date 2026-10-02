# Docker And Kubernetes API Targets

BKC should treat Docker Swarm and k3s as direct API targets. Ansible remains useful
for host bootstrap and package drift, but build, deploy, scan, and health actions
should prefer Docker or Kubernetes APIs when the platform already exposes them.

## Workstation Defaults

The workstation has these named targets:

```sh
docker context use auzix-swarm
kubectl config use-context auzix-k3s
```

Current lab-oriented names should be explicit enough to survive growth:

```sh
docker --context bkc-edge-swarm ps
docker --context bkc-esxi-swarm node ls
docker --context bkc-openstack-swarm node ls
kubectl --context bkc-esxi-k3s get all -A
```

The Docker CLI can also bypass context state for a single command:

```sh
docker --host ssh://root@swarm1.lab.auzietek.com node ls
DOCKER_HOST=ssh://root@swarm1.lab.auzietek.com docker node ls
```

Use the single-command form in automation when the target should be explicit and
repeatable. Use Docker contexts for an operator shell.

## Lab Swarm Contexts Behind The Edge

The operator workstation usually does **not** have a direct route to
`10.20.0.0/24` or OpenStack tenant networks. Do not build Docker contexts that
assume those routes exist. Use SSH aliases that jump through the reachable lab
edge host. Today that is usually `ns1` or the existing edge swarm. As IPFire
takes over NAT/VPN duties, keep the same names and move the underlying path
rather than teaching operators new random addresses.

Example `~/.ssh/config` entries:

```sshconfig
Host lab-ns1
  HostName 192.168.1.10
  User root

Host lab-edge
  HostName 192.168.1.15
  User root

Host lab-esxi-swarm-mgr
  HostName 10.20.0.121
  User admin-deploy
  ProxyJump lab-ns1

Host lab-openstack-swarm-mgr
  HostName 10.20.0.232
  User admin-deploy
  ProxyJump lab-ns1
```

Then create workstation Docker contexts against those SSH aliases:

```sh
docker context create bkc-edge-swarm \
  --docker "host=ssh://lab-edge"

docker context create bkc-esxi-swarm \
  --docker "host=ssh://lab-esxi-swarm-mgr"

docker context create bkc-openstack-swarm \
  --docker "host=ssh://lab-openstack-swarm-mgr"
```

Validation:

```sh
docker --context bkc-esxi-swarm node ls
docker --context bkc-openstack-swarm node ls
```

For the OpenStack swarm, prefer the floating/service lane (`10.20.0.232`) or an
IPFire NAT/VPN rule over one-off laptop routes. If direct SSH to the manager is
not keyed yet, use Portainer Agent or BKC-side SSH until the key is installed.

Helper files:

```text
ops/workstation-ssh/bkc-lab.conf
ops/workstation-ssh/install-bkc-lab-ssh-profile.sh
ops/workstation-ssh/setup-lab-contexts.sh
```

## Portainer Edge Endpoints

Keep Portainer itself on the existing main swarm and attach new swarms through
Portainer Agent rather than exposing the Docker TCP API.

On each new swarm manager:

```sh
docker network create --driver overlay portainer_agent_network
docker service create \
  --name portainer_agent \
  --mode global \
  --network portainer_agent_network \
  --publish mode=host,target=9001,published=9001 \
  --mount type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock \
  --mount type=bind,src=/var/lib/docker/volumes,dst=/var/lib/docker/volumes \
  portainer/agent:latest
```

The lab edge exposes swarm agents as stable Portainer Agent endpoints:

```text
swarm1.lab.auzietek.com:19091 -> 10.20.0.121:9001
swarm1.lab.auzietek.com:19092 -> 10.20.0.230:9001
```

Add those endpoints in Portainer as Agent environments. Keep the public-facing
endpoint stable even when the backend manager changes; lab-edge nginx or IPFire
NAT can absorb that move.

## BKC Runtime Contract

The BKC container image includes:

- `docker`
- `kubectl`
- `openssh-client`

The Compose runtime mounts:

- `./keys` at `/app/keys`
- `./docker/bkc/ssh_config` at `/root/.ssh/config`
- `${HOME}/.kube/config` at `/app/runtime/kube/config`

Current integration settings should point to:

```json
{
  "docker": {
    "api_mode": "host",
    "api_endpoint": "ssh://root@swarm1.lab.auzietek.com",
    "context_name": "auzix-swarm"
  },
  "kubernetes": {
    "context": "auzix-k3s",
    "kubeconfig_path": "/app/runtime/kube/config",
    "namespace": "auzix-build"
  }
}
```

The BKC public key must be installed on the Docker manager for SSH transport.
The current lab has that key installed on `root@swarm1.lab.auzietek.com`.

## Division Of Labor

- Docker API: swarm nodes, stacks, services, image build/import, service update,
  stack deploy/remove, log reads.
- Kubernetes API: namespaces, apply/delete, rollout status, pod/service/event/log
  reads.
- SSH: OS bootstrap, emergency repair, one-off host inspection, and key
  installation.
- Ansible: broader host convergence when repeated package and config state matters.
